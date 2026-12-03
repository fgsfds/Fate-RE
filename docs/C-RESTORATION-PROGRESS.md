# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 256,543 | 61.871% |
| Inline assembly in C objects | 23,570 | 5.684% |
| Standalone assembly | 132,437 | 31.940% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **156,007 bytes (37.625%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (68.06%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/actor-117-tile-build/validation.json`,
`work/actor-117-tile-audit-final.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- Next: tile setup in actors 123–128 of
  `initialize_board_actors`; see the attempts index for operand constraints.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
