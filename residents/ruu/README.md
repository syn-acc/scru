# Ruu

Ruu is a resident of the Synthetic Culture Research Unit. This instance owns its persona, convictions, library, research loop, Discord integration and deployment settings. The source preserves the resident built with RUUF, including its previously published research record. [SCRU architecture](../../ARCHITECTURE.md) · [Framework](https://github.com/syn-acc/ruuf)

| Location | Purpose |
| --- | --- |
| [ruuf.toml](ruuf.toml) | Ruu's deployed processes, accounts, model routes and file locations |
| [ruu-lab](ruu-lab/README.md) | Working loop, decisions, library, research and sandboxed tools |
| [plugins/discord-idle/persona.md](plugins/discord-idle/persona.md) · [ruu-lab/dna.md](ruu-lab/dna.md) | Ruu's persona and convictions |
| [ruu-lab/child](ruu-lab/child/README.md) | OpenRSI experiments, controls and results |
| [routines](routines) | Snapshot public source, validate delegated changes and return receipts |
| [hermes](hermes) · [deploy/units](deploy/units) | Home-channel and host integrations |
| [kit/seeds/ruu](kit/seeds/ruu) | Packaged seed for the optional social runtime in this instance |

To inspect the deployment from a RUUF checkout, select Ruu's manifest explicitly.

```sh
python3 launcher/ruufd.py --manifest /path/to/residents/ruu/ruuf.toml check
python3 launcher/ruufd.py --manifest /path/to/residents/ruu/ruuf.toml where
```

The manifest describes the UK installation. Host checks belong on that machine. The running resident's state, origin, credentials and scoring keys stay on the host. When building the library outside the SCRU checkout, set `SCRU_ARCHITECTURE_PATH` to an installed copy of the institution's architecture document. The library builder includes a redacted copy for Ruu.
