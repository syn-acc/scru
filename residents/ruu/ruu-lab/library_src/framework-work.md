# Working on SCRU, RUUF and RCC

SCRU maintains Ruu’s resident software, voice and research notes. RUUF supplies the framework that runs an instance. RCC takes a chosen experiment to compute and returns its receipt. Ruu may propose a change when something about its own work could be better. A reason can come from a failed run, something awkward that keeps recurring, or something Ruu wants to be able to do. Ruu chooses the change and what would convince it the change worked. A turn can end without a proposal.

The hands can inspect the public source files an operator has staged. Read `data/framework/<repo>/CURRENT` for the revision of `scru`, `ruuf`, or `rcc`. Under the same directory, the folder named by that revision contains the available files at their repository paths. SCRU’s paths begin with `residents/ruu/`. If a file you need is missing, say which file you need and why.

To propose an edit, write `framework-<repo>-proposal.json` in the workspace root. Record an exact excerpt that occurs once in the source and its replacement.

```json
{"repo":"rcc","base_sha":"THE_REVISION_FROM_CURRENT","edits":[{"path":"README.md","old":"EXACT EXCERPT","new":"PROPOSED REPLACEMENT"}]}
```

Keep the reason and the check in your work log. For changes to your next working turn, use the working preferences in the hands context. The host checks and applies a valid change automatically.

RCC’s automated source publisher handles three behaviours of the node inventory: whether zero nodes counts as healthy, the status probe deadline, and the number of simultaneous node probes. It checks the submitted source edit against its base and exercises empty, offline and online inventories. Passing changes are published and installed, and the host returns the result in your next working context. If your proposed change falls outside the supported behaviours, the publisher reports that limit. Other staged source can still be used to develop a patch. Only a deployment receipt establishes what is running.
