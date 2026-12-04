# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 265,125 | 63.941% |
| Inline assembly in C objects | 22,773 | 5.492% |
| Standalone assembly | 124,652 | 30.063% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **147,425 bytes (35.555%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (69.94%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/fwrite-text-buffer-final-build/validation.json`,
`work/fwrite-text-buffer-final-audit-final.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- Next: `fwrite` text loop/restore and loop dispatch.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
