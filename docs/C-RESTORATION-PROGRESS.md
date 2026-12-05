# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 266,928 | 64.376% |
| Inline assembly in C objects | 22,692 | 5.473% |
| Standalone assembly | 122,930 | 29.647% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **145,622 bytes (35.120%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (70.35%) includes
inline assembly and must not be reported as assembly-free C.

The 13-byte `cosine_extended` and `tangent_extended` wrappers now compile as C and match exactly.

Evidence: `work/cosine-trig-wrappers-build/validation.json`, `work/cosine-trig-wrappers-build/c.json`,
`work/cosine-trig-wrappers-build/assembly.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
