# Continuing work across sessions

Each model needs the source tree, including the data, [AGENTS.md](../AGENTS.md), [HANDOVER.md](../HANDOVER.md) and the [next session prompt](../tools/next_run.md). If your client ignores AGENTS.md, paste the prompt and attach the checkout. A new cloud environment with an empty remote needs the source archive extracted into its existing checkout first. Keep local changes. The source archive omits Git metadata, the virtual environment and compiled files.

## Optional five-hour timer

This checkout includes a foreground timer for an **awake Linux or macOS host**. No timer is activated by installation or launch. The current Cloud workspace exposes no persistent wake service or account quota meter. A process in a suspended workspace cannot start a fresh cloud session. An elapsed five hours does not guarantee that an account's usage limit has reset.

Use a trusted local Git checkout, a signed-in Codex CLI with the necessary plan access and an environment where the project builds. Use a separate working copy dedicated to these runs to avoid conflicting human edits. If starting with a standalone archive in a new empty folder, extract it, enter the project directory and run `git init` once. Review the prompt and the agent instructions first. Preview the command without making an agent call with the following command.

```sh
python3 tools/five_hours.py
```

To start the repeating timer on that host, keep this terminal running.

```sh
python3 tools/five_hours.py --loop
```

The first run starts after five hours. Later starts are spaced five hours apart. Press Ctrl+C to stop. To run one task immediately and exit, replace `--loop` with `--once`. By default Codex uses the locally configured model. Append `--model gpt-6.3-astra` for high effort if the local account offers that model. Other assistants can use the same prompt and handover in their own task scheduler.

Each invocation consumes normal account usage, can edit the checkout, and uses the CLI's workspace-write sandbox. The launcher uses no stored credentials of its own. It passes the prompt via stdin, locks the checkout against overlapping timer instances, leaves output in the terminal and starts a fresh ephemeral session each time. Local changes persist. A wall-clock timeout of 4 h 40 min can interrupt a job and leave partial changes. Review failures before continuing. Nonzero exits wait for the next slot. No catch-up burst runs after a long job. This timer cannot detect a depleted quota, recover a suspended host, or coordinate multiple machines.

## What the Cloud setup draft does

The [install script and start skill](cloud-setup.md) are included for inspection. The Cloud onboarding skill uses a permissioned operation to save an environment configuration draft. Review the draft before applying it to future workspaces. The script checks for pyproject.toml and uv.lock in /workspace/engine-sim, selects GCC, uses system certificate roots and caches under /workspace, runs `uv sync --locked` to build the native module and install the pinned environment, then runs the headless CLI and offscreen test suite. The shell stops on an error or unset variable. Dependency installation can access package servers and execute build steps.

The start skill is written guidance for future agents. It explains which checkout and docs to use, how to rebuild, check numerical closure, run pressure comparisons and start Qt from the graphical desktop. Neither part publishes the project, edits the remote, registers a daemon or schedules follow-up tasks.

## Git compatibility

GitHub reports SHA-256 as this repository's Git object format. Use a current Git client and clone the existing remote when setting up a new machine. Check with `git rev-parse --show-object-format`. The initial empty Cloud checkout used SHA-1, so its first commits were transferred through a separate SHA-256 bare repository with Git fast-export and fast-import. The same files have different commit IDs in those two histories. Use the GitHub commit IDs when referencing published commits.

If a legacy checkout cannot fetch or push because its format differs, preserve the local tree, clone the remote into a separate directory and transfer only reviewed changes. Never change the object format of a populated checkout in place. Use ordinary fast-forward pushes and check the remote tip first.
