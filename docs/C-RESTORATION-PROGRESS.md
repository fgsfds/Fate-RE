# Current C restoration status

Accepted baseline: [c73f85c](https://github.com/fgsfds/Fate-RE/commit/c73f85c911e64d360a5353b0a8fcbea042e993e2).
The 741,347-byte executable matches the pinned image, including relocations.
Full validation: 901 tests, 402 fixtures, 899 compiler units.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 254,714 | 61.430% |
| Inline assembly in C objects | 23,570 | 5.684% |
| Standalone assembly | 134,266 | 32.381% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **157,836 bytes (38.066%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (67.62%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/apply-video-tables-build/validation.json`,
`work/apply-video-tables-audit-final.json` and
[CI](https://github.com/fgsfds/Fate-RE/actions/runs/46997541125).
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- `apply_video_mode` has 533/898 instruction bytes restored. The saved
  `work/apply-video-focus-next/02-literal-focus-row` probe recovers the ECX
  arrow-coordinate push and repaint routing; qualify its union before replacing
  production. `03-implicit-boolean` emits identical CODE, so do not repeat it.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
