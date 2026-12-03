# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 262,529 | 63.315% |
| Inline assembly in C objects | 23,570 | 5.684% |
| Standalone assembly | 126,451 | 30.497% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **150,021 bytes (36.181%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (69.50%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/actor-byte-pairs-build/validation.json`,
`work/actor-byte-pairs-audit-final.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- Next: remaining startup-actor scalar bytes; a qualified probe is at
  `work/actor-constant-bytes-next/01-sequence/qualification.json`.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
