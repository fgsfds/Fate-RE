# Fate-RE restoration

- Work in English on the requested branch. Use the matching-decomp plugin on demand.
- Use Python 3.12 with the pinned wheels in tools/inputs/wheels. Start with
  `python tools/restore.py context <routine>`. Keep probes and logs in ignored work/.
- Follow the [build workflow](docs/RESTORATION-WORKFLOW.md). Serialize pinned
  windowless DOSBox launches in this checkout. Skip gameplay smoke.
- [Plan a batch](docs/RESTORATION-WORKFLOW.md#plan-a-batch) across Fate and Build.
  Try whole units first. Compare both measured profiles when available.
  Run focused `restore.py batch <units> --reuse-checks` while iterating.
  Group several integrations into one checkpoint. Aim for 500–1,000 new
  compiler bytes, a coherent module or linker milestone, or 60–90 productive
  minutes. Stop earlier for risk, owner direction or a quota boundary.
  Run `batch --finish` once with fresh checks. Group plugin fixes by checkpoint.
  After an authorized push, watch the exact SHA alongside independent work.
  Resolve failures before publishing again.
- Prefer readable C. Require exact bytes and LE sites, classes and targets.
  Freeze inputs before acceptance. For a single exact check use
  `python tools/restore.py validate --build work/<batch>`.
  Report [remaining assembly](docs/RECONSTRUCTION.md#inline-assembly-audit)
  as standalone plus inline source, showing each share of total CODE.
  Report selected precompiled libraries separately for each build.
  Preserve source attribution and licenses.
- Apply the [binary dependency policy](docs/BINARY-DEPENDENCIES.md).
  Aim for zero precompiled CODE. Prefer verified source-built libraries
  and count any selected vendor dependencies separately.
  Extracted game objects are temporary. Count neither extracts nor reused
  binaries as recovered source. Preserve supported original hand assembly.
- Follow the [conventional build migration](docs/HISTORICAL-LINKING.md#conventional-build-migration).
  Aim for 80% source recovery and 20% toolchain and build work. Keep the
  exact build as default until every promotion check passes.
  Preserve symbolic OMF fixups. Keep experimental WLINK inputs independent
  of the reference image and placement inventories.
