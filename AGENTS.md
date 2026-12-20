# Fate-RE restoration

- Work in English on the requested branch. Use the matching-decomp plugin on demand.
- Use Python 3.12 with the pinned wheels in tools/inputs/wheels. Start with
  `python tools/restore.py context <routine>`. Keep probes and logs in ignored work/.
- Follow the [build workflow](docs/RESTORATION-WORKFLOW.md). Serialize pinned
  windowless DOSBox launches in this checkout. Skip gameplay smoke.
- [Plan a batch](docs/RESTORATION-WORKFLOW.md#plan-a-batch) across Fate and Build.
  Try whole units first. Use `restore.py batch` for focused checks and
  `batch --finish` for full validation. Group plugin fixes by checkpoint.
- Prefer readable C. Require exact bytes and LE sites, classes and targets.
  Freeze inputs before acceptance. For a single exact check use
  `python tools/restore.py validate --build work/<batch>`.
  Report [inline assembly separately](docs/RECONSTRUCTION.md#inline-assembly-audit).
  Preserve source attribution and licenses.
- Apply the [binary dependency policy](docs/BINARY-DEPENDENCIES.md).
  Keep source-built objects distinct from verified vendor dependencies.
  Extracted game objects are temporary. Count neither extracts nor reused
  binaries as recovered source. Preserve supported original hand assembly.
- Follow the [conventional build migration](docs/HISTORICAL-LINKING.md#conventional-build-migration).
  Aim for 80% source recovery and 20% toolchain and build work. Keep the
  exact build as default until every promotion check passes.
  Preserve symbolic OMF fixups. Keep experimental WLINK inputs independent
  of the reference image and placement inventories.
