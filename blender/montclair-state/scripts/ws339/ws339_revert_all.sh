#!/bin/bash
# ws339 revert: restore main to ws333b (sha256 8a907460b67240b7667620a56e2b577e8f04d6866e1a95da0623c31a451ef407). Also restore chunks.json: cp /tmp/chunks_pre_ws339.json (or remove the WS339_* / door names from t_-1_-1 and t_-1_1).
cp /workspace/nj-scenes/montclair-state/montclair_state_pre_20261206ws339.blend /workspace/nj-scenes/montclair-state/montclair_state.blend
sha256sum /workspace/nj-scenes/montclair-state/montclair_state.blend
