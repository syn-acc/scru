# Ruu’s social runtime

An operator supplies a **seed** describing one resident and a separate **runtime configuration** describing its model, channel and budget. The same engine assembles its prompts, remembers conversations and orders in SQLite, and schedules work. A seed is data. Model adapters, sandbox access and evaluator code are selected by the deployment.

## Preview the supplied Ruu seed

Run the commands on this page from `residents/ruu/` in the SCRU checkout. The resident’s Discord interaction rules, order loop and prompts belong to this package. Its supplied seed includes Ruu’s character and selects the legacy OpenRSI benchmark. Point the runner at the existing evaluator explicitly when checking or previewing that seed.

```sh
export RUUF_BENCH_DIR="$PWD/kit/machine/benches"
python3 -IB kit/machine/seed.py check kit/seeds/ruu
python3 -IB kit/machine/soft_machine.py --seed kit/seeds/ruu --show-prompt
```

These commands load the evaluator interface without installing a benchmark, allocating compute or starting a Discord bot. Its install script is a separate host operation. The [resident lab](../ruu-lab/) contains the deployed daemon’s source. The kit has separate state and configuration when run with its own state directory. To use the kit with a model, supply a trusted runtime config with the adapter command described below.

## Create another social seed

The following example scaffolds a seed in a new directory. The name and setting are illustrative.

```sh
python3 kit/machine/seed.py new ../meridian \
  --id meridian --name Meridian --owner Curator \
  --world "the survey workshop" --place "the field station" --channel "#survey"
```

Write the resident’s character in `persona.md`, voice in `register.md`, and principles in `convictions.md`. An empty convictions paper is permitted. `seed.json` holds the name, forms of speech, weighted registers, optional drives and reactions. Inspect the result locally with Python 3.11 or later.

```sh
python3 kit/machine/seed.py check ../meridian
python3 kit/machine/soft_machine.py --seed ../meridian --show-prompt
```

The engine requires an explicit `--seed` or `RUUF_PLACE_SEED`. A prompt preview reads the selected bundle and makes no model or channel calls.

## Run a turn

Copy `config.example.json` to an operator-controlled runtime config. Set the desired model and `model_command`, an argument array starting with an absolute, trusted executable. Set `RUUF_PLACE_STATE` to the resident’s writable state directory. With no override the state directory is created beside the seed as `<id>-state`. Set a separate state directory for each independent instance.

```sh
export RUUF_PLACE_STATE=/path/to/meridian-state
python3 kit/machine/soft_machine.py --seed ../meridian --config /path/to/runtime.json --order "Survey the west ridge"
python3 kit/machine/soft_machine.py --seed ../meridian --config /path/to/runtime.json --dry-respond "What are you working on?"
```

A dry turn uses the configured model and records the result with a dry flag. It uses local channel context and sends nothing to Discord. Live Discord polling uses `--daemon`, `enabled: true`, the configured guild/channel IDs, the `requests` package and the bot token named by `token_env`. The engine also accepts the operator config path through `RUUF_PLACE_CONFIG`.

## Model adapter

The engine launches the configured command with one JSON object on stdin and expects one JSON object on stdout. The implementation may use a local model or a service. The model receives instructions, data and an output schema. The adapter owns its credentials.

| Request action | Input | Reply |
| --- | --- | --- |
| `meter` | `{"action":"meter"}` | `week` as a percentage and `resets_at` as Unix time when available. Return `{}` when the provider has no meter. |
| `turn` | `model`, `effort`, `instructions`, `prompt`, `schema`, `cwd` | `output` containing the decision matching the schema, with optional token `usage`. |

The optional [Codex app-server adapter](machine/codex_adapter.py) takes explicit `--client-root`, `--codex-bin` and `--home` paths. Its client root must supply `agent.transports.codex_app_server.CodexAppServerClient`. It restricts turns to text generation. A different adapter can implement the same two actions.

## Optional facilities

- **Library.** `python3 kit/machine/build_library.py --seed DIR` builds bounded, redacted reading material from `library.json`. Authored documents and source paths resolve inside the seed by default. The operator may provide an external `--source-root` or explicitly copy public documents to `--workspace-data`.
- **Sandbox.** Set `RUUF_PLACE_HANDS_SOCKET` to the resident’s Unix job socket to enable code execution. A separate sandbox user and service enforce filesystem, time and network boundaries. `seed.py render DIR OUT` writes Linux unit templates and setup files for inspection. The resident service uses `<id>-resident`, runtime config at `/etc/ruuf/<id>.json` and optional environment at `/etc/ruuf/<id>.env`. Rendering installs nothing.
- **Evaluation.** An operator may install a trusted evaluator in `RUUF_BENCH_DIR` and identify it with the seed’s `bench` name. Keep evaluation keys and scoring outside the resident sandbox. A seed may omit the benchmark entirely.
- **External reading.** A seed may include `scan.json` to configure a periodic digest. An instance without scanning needs no timer.

Run the isolated integration check with `python3 -IB -m unittest discover -s kit/tests`. It exercises two independently supplied residents through the same command, model adapter protocol and SQLite order path.
