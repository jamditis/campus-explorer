"""The entrance hall of one storey before the east link: its doors, the letters over them and the
windows to the south. Pure."""

from . import wing


def parts(plan):
    out = wing.parts(plan)
    p = plan["pulls"]
    line = wing.Wing(plan).body.line(p["side"])
    s0 = plan["ring"][0][0]
    rods = []
    for at in p["at"]:
        low, high = ((*line.at(at - s0, -p["out"]), z) for z in p["z"])
        rods.append(("steel", p["radius"], low, high))
        for z in p["z"]:
            foot = (*line.at(at - s0, 0.125), z)
            rods.append(("steel", p["radius"], (*line.at(at - s0, -p["out"]), z), foot))
    label, made, _ = out[0]
    return [(label, made, rods), *out[1:]]
