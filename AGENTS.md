# Fate-RE restoration

- Work in English on the requested branch. Use the matching-decomp plugin on demand.
- Use Python 3.12 with the pinned wheels in tools/inputs/wheels. Start with
  `python tools/restore.py context <routine>`. Keep probes and logs in ignored work/.
- Follow the [build workflow](docs/RESTORATION-WORKFLOW.md). Serialize pinned
  windowless DOSBox launches in this checkout. Skip gameplay smoke.
- Prefer readable C. Require exact bytes and LE sites, classes and targets.
  Run `python tools/restore.py validate --build work/<batch>` on frozen inputs.
  Report [inline assembly separately](docs/RECONSTRUCTION.md#inline-assembly-audit).
  Preserve source attribution and licenses.
- Follow [historical build priorities](docs/HISTORICAL-LINKING.md).
  Preserve symbolic OMF fixups. Keep experimental WLINK inputs independent
  of the reference image and placement inventories.
