# Cloud setup draft

These are the two fields in the saved setup draft for this checkout. See [continuation](continuation.md) for their purpose, when they run and what access they require.

## Install script

```sh
#!/usr/bin/env bash
set -eu
cd /workspace/engine-sim
export CC=gcc CXX=g++ UV_SYSTEM_CERTS=true UV_CACHE_DIR=/workspace/.uv-cache
export XDG_CACHE_HOME=/workspace/.cache
if [ ! -f pyproject.toml ] || [ ! -f uv.lock ]; then
    echo "Engine Lab sources are absent. Restore the project in /workspace/engine-sim before building." >&2
    exit 1
fi
uv sync --locked
.venv/bin/engine-sim --headless
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
```

## Start skill

Each task already has an isolated workspace. Work in the existing /workspace/engine-sim checkout. Do not create a Git worktree unless explicitly requested. Inspect git status and preserve any local source files. Read README.md and HANDOVER.md. The project was prototyped from an empty remote, so verify that pyproject.toml and uv.lock exist before trying to build.

From /workspace/engine-sim, set CC=gcc, CXX=g++, UV_SYSTEM_CERTS=true, UV_CACHE_DIR=/workspace/.uv-cache and XDG_CACHE_HOME=/workspace/.cache in the shell. Run uv sync --locked after native changes or when .venv is missing. Check .venv/bin/engine-sim --headless for a finite indicated-power result and periodic closure below 1e-7. Run QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q including the 3D viewport tests. Run .venv/bin/python benchmarks/predict.py for measured pressure comparisons.

There is no background service. For interactive use, start the Cloud desktop and run /workspace/engine-sim/.venv/bin/engine-sim in its graphical terminal. Verify the 3D assembly, try orbit and scrub the crank angle. The cloud shell may have no display and the desktop may lack audio output. Check sound with .venv/bin/engine-sim --inertia .7 --load 85 --propeller 12 --wav /workspace/scratch/shaft.wav and inspect the rendered WAV separately.
