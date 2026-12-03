# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 263,612 | 63.576% |
| Inline assembly in C objects | 23,570 | 5.684% |
| Standalone assembly | 125,368 | 30.235% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **148,938 bytes (35.920%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (69.76%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/actor-word-immediates-build/validation.json`,
`work/actor-word-immediates-audit-final.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- Next: remaining startup-actor register and tile stores.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
