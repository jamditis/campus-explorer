"""Shared tile images (tools/web-export/share_tex.mjs): what the manifest and the CI check read."""

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "web-export"))

import glb_refs  # noqa: E402


def write_glb(path, gltf):
    text = json.dumps(gltf).encode()
    text += b" " * (-len(text) % 4)
    body = struct.pack("<II", len(text), 0x4E4F534A) + text
    Path(path).write_bytes(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)


class GlbRefsTest(unittest.TestCase):
    def test_external_uris_relative_to_the_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "lite").mkdir()
            images = [
                {"uri": "../tex/a.webp"},
                {"bufferView": 0, "mimeType": "image/webp"},
                {"uri": "data:image/png;base64,AA"},
            ]
            write_glb(Path(d) / "lite" / "t_0_0.glb", {"images": images})
            write_glb(Path(d) / "t_0_0.glb", {"images": [{"uri": "tex/a.webp"}]})
            write_glb(Path(d) / "skirt.glb", {"asset": {}})
            self.assertEqual(glb_refs.image_files(d, "lite/t_0_0.glb"), ["tex/a.webp"])
            self.assertEqual(glb_refs.image_files(d, "t_0_0.glb"), ["tex/a.webp"])
            self.assertEqual(glb_refs.image_files(d, "skirt.glb"), [])

    def test_the_detail_levels_of_a_square_say_what_they_stand_for(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(glb_refs.level_squares(d))
            (Path(d) / "levels").mkdir()
            tiles, whole, box = ["t_-1_2.glb"], ["sw_clocks_t_-1_2.glb"], [0, 1, 2, 3, 4, 5]
            for level, error in ((1, 0.12), (2, 0.25)):
                square = {"at": [-1, 2], "level": level, "error": error, "tiles": tiles}
                square |= {"whole": whole, "boxes": [None, box, None, None]}
                scene = {"extras": {"square": square}}
                write_glb(Path(d) / "levels" / f"{level}_-1_2.glb", {"scenes": [scene]})
            (Path(d) / "leaves_t_-1_2.glb").write_bytes(b"")
            got = glb_refs.level_squares(d)
            self.assertEqual(got["errors"], [0.12, 0.25])
            (entry,) = got["squares"]
            self.assertEqual(entry["tiles"], ["t_-1_2.glb", "leaves_t_-1_2.glb"])
            self.assertEqual((entry["at"], entry["whole"]), ([-1, 2], whole))
            self.assertEqual(entry["files"], ["levels/1_-1_2.glb", "levels/2_-1_2.glb"])
            sizes = [(Path(d) / f).stat().st_size for f in entry["files"]]
            self.assertEqual(entry["bytes"], sizes)
            self.assertEqual(entry["cells"], [{"q": 1, "box": box}])

    def test_geometry_packs_are_files_the_tile_names(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "lite").mkdir()
            gltf = {
                "images": [{"uri": "../tex/a.webp"}],
                # the binary chunk and the meshopt fallback buffer have no URI; a pack does
                "buffers": [
                    {"byteLength": 8},
                    {"byteLength": 99},
                    {"uri": "../geo/p.bin", "byteLength": 4},
                ],
            }
            write_glb(Path(d) / "lite" / "t_0_0.glb", gltf)
            self.assertEqual(glb_refs.uri_files(d, "lite/t_0_0.glb"), ["tex/a.webp", "geo/p.bin"])
            self.assertEqual(glb_refs.image_files(d, "lite/t_0_0.glb"), ["tex/a.webp"])

    def test_the_box_of_a_tile_leaves_out_meshes_drawn_as_copies(self):
        # Trees, shrubs and posts are one mesh at the world's origin and a list of places.
        # Counted as it stands, the mesh drew the box of a tile 1.9 km away back to the
        # origin, and a phone held that tile as "0 m away".
        gltf = {
            "accessors": [
                {"componentType": 5126, "min": [-400, 40, -1900], "max": [-330, 45, -1800]},
                {"componentType": 5126, "min": [-3, 0, -3], "max": [3, 12, 3]},
                {"componentType": 5126},
            ],
            "meshes": [{"primitives": [{"attributes": {"POSITION": i}}]} for i in (0, 1)],
            "nodes": [
                {"mesh": 0},
                {
                    "mesh": 1,
                    "extensions": {"EXT_mesh_gpu_instancing": {"attributes": {"TRANSLATION": 2}}},
                },
            ],
            "scenes": [{"nodes": [0, 1]}],
        }
        with tempfile.TemporaryDirectory() as d:
            write_glb(Path(d) / "a.glb", gltf)
            self.assertEqual(glb_refs.ground_box(Path(d) / "a.glb"), [-400, -1900, -330, -1800])
            write_glb(Path(d) / "b.glb", {**gltf, "scenes": [{"nodes": [1]}]})
            # only copies: no box, so the manifest takes the tile's own square
            self.assertIsNone(glb_refs.ground_box(Path(d) / "b.glb"))

    def test_shared_bytes_count_each_file_once(self):
        tiles = [{"tex": ["tex/a.webp", "tex/b.webp"]}, {"tex": ["tex/a.webp"]}, {}]
        sizes = {"tex/a.webp": 100, "tex/b.webp": 7, "tex/c.webp": 50}
        self.assertEqual(glb_refs.shared_bytes(tiles, sizes), 107)


if __name__ == "__main__":
    unittest.main()
