# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 260,722 | 62.879% |
| Inline assembly in C objects | 23,570 | 5.684% |
| Standalone assembly | 128,258 | 30.932% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **151,828 bytes (36.617%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (69.07%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/actor-209-tile-build/validation.json`,
`work/actor-209-tile-audit-final.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- Next: inspect tile setup after actor 180 of
  `initialize_board_actors`; see the attempts index for operand constraints.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
