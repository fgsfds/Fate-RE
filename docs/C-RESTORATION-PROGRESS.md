# Current C restoration status

The 741,347-byte executable matches the pinned image, including relocations.

| Attribution | Bytes | CODE |
| --- | ---: | ---: |
| Compiler-generated instructions | 264,847 | 63.874% |
| Inline assembly in C objects | 22,773 | 5.492% |
| Standalone assembly | 124,930 | 30.130% |
| Unattributed instructions and tables | 2,089 | 0.504% |

Remaining assembly including inline: **147,703 bytes (35.622%)**.
Unknowns comprise 1,688 instruction bytes in 61 spans and 401 table bytes;
they receive no native-C credit. C-object inventory coverage (69.87%) includes
inline assembly and must not be reported as assembly-free C.

Evidence: `work/fwrite-entry-status-build/validation.json`,
`work/fwrite-entry-status-audit-final.json`.
Ignored scratch may be absent in a fresh checkout; regenerate attribution using
[RECONSTRUCTION.md](RECONSTRUCTION.md#inline-assembly-audit).

## Continue from here

- Next: `fwrite` binary-chunk, post-copy pointer and text-mode lifetimes.
- See [unresolved attempts](C-RESTORATION-ATTEMPTS.md) for compiler blockers,
  [workflow](RESTORATION-WORKFLOW.md) for commands, and
  [Watcom techniques](WATCOM-IDIOMS.md) before another probe.
- Source, typed binders, inventories and fixtures are the detailed record of
  completed restorations. Do not append per-batch histories here.
