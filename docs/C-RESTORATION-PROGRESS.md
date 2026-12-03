# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 263,402 | 63.526% |
| Inline assembly in C objects | 23,570 | 5.684% |
| Standalone assembly | 125,578 | 30.286% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **149,148 bytes (35.971%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (69.71%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/actor-word-sequence-build/validation.json`,
`work/actor-word-sequence-audit-final.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- Next: remaining startup-actor word stores.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
