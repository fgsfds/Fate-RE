# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 254,894 | 61.474% |
| Inline assembly in C objects | 23,570 | 5.684% |
| Standalone assembly | 134,086 | 32.338% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **157,656 bytes (38.022%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (67.66%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/actor-106-byte-build/validation.json`,
`work/actor-106-byte-audit-final.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- Next: actor 106's coordinate index and stores in
  `initialize_board_actors`; see the attempts index for the register constraint.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
