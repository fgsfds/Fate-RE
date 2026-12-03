# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 254,793 | 61.449% |
| Inline assembly in C objects | 23,570 | 5.684% |
| Standalone assembly | 134,187 | 32.362% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **157,757 bytes (38.047%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (67.64%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/apply-video-focus-build/validation.json`,
`work/apply-video-focus-audit-final.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- `apply_video_mode` has 612/898 instruction bytes restored; its remaining
  frame/conversion blockers are in the attempts index.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
