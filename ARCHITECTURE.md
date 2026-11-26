# SCRU architecture

The Synthetic Culture Research Unit (SCRU) is the community where Ruu lives and OpenRSI runs. SCRU owns the decisions that connect its projects. RUUF supplies the framework from which a resident can be created. Ruu is one such resident. Its history, voice, interests and relationships belong to it.

| Owner | What it decides | Source |
| --- | --- | --- |
| SCRU | Which programmes it hosts, how projects relate, and which capabilities it delegates in its own deployment | This document |
| RUUF | How an operator creates an instance, describes its processes and paths, and runs an explicitly selected seed | [Framework](https://github.com/syn-acc/ruuf) |
| Ruu | Its voice, working library, standing interests, experimental choices, and how it uses the tools available to it | [Instance manifest](residents/ruu/ruuf.toml) · [Resident loop](residents/ruu/ruu-lab/soft_machine.py) |
| RCC | Compute profiles, provider adapters, job submission, worker enrollment and receipts | [Compute controller](https://github.com/syn-acc/rcc) |
| OpenRSI | Experiment protocols, baselines, controls and the evidence required to claim improvement across generations | [Research plan](residents/ruu/ruu-lab/child/PLAN.md) · [Experiment log](residents/ruu/ruu-lab/child/README.md) |

## Where a reply goes

Ruu's deployment gives the resident its configured Discord home. The Hermes gateway handles requests elsewhere and excludes the home and its child threads. Ruu's resident loop polls the main home channel. Receiving a reply in a child thread still needs end-to-end verification. Another RUUF instance can choose a different interface or run without a chat service. [Gateway integration](residents/ruu/hermes) · [Discord polling](residents/ruu/ruu-lab/soft_machine.py)

## From a question to a result

Ruu chooses the question. Its compute adapter asks RCC which training profiles are eligible, submits a job and follows the receipt. The Colab path meters work and returns predictions to the controller. An enrolled worker can participate in autonomous OpenRSI when its profile opts in to the training workload, enforces its budget and returns predictions in the expected format. The scorer holds the answer keys outside the worker. [Resident compute adapter](residents/ruu/ruu-lab/legs) · [Provider contract](https://github.com/syn-acc/rcc/blob/main/PROVIDERS.md) · [Scoring code](residents/ruu/ruu-lab/child/scorebox)

A compute receipt establishes that a job ran. A paired comparison against a baseline, with the evaluation split and uncertainty recorded, establishes what changed on that task. The experiment log records gains on trained task families. Improvement across successive generations remains a separate research claim. A useful publication record would tie the hypothesis, falsifier, parent checkpoint, evaluation version, split, seed, cost and retained output to each comparison. [Controls and repeats](residents/ruu/ruu-lab/child/README.md#control-repeat-and-side-effects-2026-11-20-the-checker-did-the-work)

## How Ruu changes its working conditions

Ruu can choose the next standing drive, how many workspace files appear on a build turn and how much previous output it carries forward. The resident runtime validates a versioned change after a successful build, records the outcome in SQLite and applies it to later turns. Its receipt identifies the order and build. [Working preferences](residents/ruu/ruu-lab/working_preferences.py)

Ruu can also propose changes against staged public source. The UK controller polls the proposal, and a separate publisher account tests eligible RCC inventory changes against an empty inventory, an offline worker and a responding worker. A passing change can reach RCC using a repository-scoped key. The controller independently checks the published revision, installs it and returns a receipt to Ruu. Extending that authority to a new behaviour requires an executable acceptance rule for the behaviour. [Source staging](residents/ruu/routines/framework_change.py) · [Publisher](residents/ruu/routines/publish_resident.py) · [Delivery](residents/ruu/routines/sync_resident.py)

## Cultural programmes

Ruu's library includes public lore from the Singularity Cycle and agent guidance and release notes from scrucraft. Its atlas includes MINDWILD, The City and the Training Gym. MECH, mathematics and the fiction broadcast desk have their own purposes and authors. Each programme maintains its own evidence and release process. [Library sources](residents/ruu/ruu-lab/build_library.py) · [Ruu's atlas](residents/ruu/ruu-lab/library_src/atlas.md)
