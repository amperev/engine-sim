# Engine Lab contributor guide

The goal is a local, open-source 3D engine design and simulation tool grounded in reproducible measurements. Keep claims specific to the models, operating ranges and hardware actually checked. The first implementation covers four-stroke piston engines.

## Starting a session

1. Check `git status --short --branch` and preserve all existing work, including untracked files. Read HANDOVER.md, README.md, docs/research.md and docs/plan.md. Follow the research index to the underlying sources and investigate gaps before changing physics. These instructions work with any coding assistant or human contributor.
2. Pick one small, testable milestone. Review primary sources and the relevant docs before implementing. Record assumptions, units, reference data provenance and redistribution rights. Ask for missing rights before importing assets. Use original art and code.
3. From the project root use a C++20 compiler, uv and the locked environment. On Linux run the following commands.

```sh
export CC=gcc CXX=g++
uv sync --locked
.venv/bin/engine-sim --headless
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python benchmarks/predict.py
.venv/bin/python benchmarks/sensitivity.py
```

Rebuild with `uv sync --locked --reinstall-package engine-sim-lab` after native edits if the editable extension is stale. Check the distribution name in pyproject.toml. Qt needs a graphical session for interactive use. Offscreen tests require Mesa EGL with OpenGL 3.3.

## Boundaries and quality

- Native code in native/ operates in SI with crank angles in degrees at the API. Keep Python conversions and input validation in src/enginesim/model.py. Exercise both CLI and GUI paths. Maintain compatibility with saved builds.
- Separate numerical convergence, conservation, geometry checks and physical validation. Keep independent measurements and holdouts out of calibration. Preserve negative results. Treat preset names as starting geometries. Never fit performance to an advertised spec, audio, or visuals.
- Verify changes to the motion in world coordinates. For sound check events, frequency, sampling and stability, then audition the exported WAV if possible. Report playback limitations. Keep physics independent of frame rate and device audio.
- Update HANDOVER.md at a meaningful checkpoint or before context runs low. Include changed files, commands and actual results, unresolved issues and the next bounded step. Include a fresh-session prompt. Stop early if blocked and record the blocker. Do not publish, push, schedule extra jobs or change access without authorization.
