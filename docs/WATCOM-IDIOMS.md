# Watcom matching techniques

Use pinned Watcom 10.5 and defined C for the proven input domain. A matching
expression does not establish a matching routine. Target-specific failed probes
belong in [attempts](C-RESTORATION-ATTEMPTS.md).

## Compiler idiom regression suite

Source: `tools/tests/fixtures/watcom_idioms.c`.
Snapshots: `tools/data/watcom-idioms.json`.

```powershell
python tools/check_watcom_idioms.py
python tools/check_watcom_idioms.py --clean
python tools/check_watcom_idioms.py --observe --build work/idiom-research
```

| Variant | Flags |
| --- | --- |
| `id4` | `/4r /s /or /bt=dos` |
| `id3` | `/3r /s /bt=dos` |
| `idsize` | `/4r /s /os /bt=dos` |

The suite checks CODE, public layout, externals and OMF fixups, ignoring timestamp
comments. Probes never enter production or count as restoration. Add the smallest
freestanding expression, inspect observe output, add semantic cases to
`test_watcom_idioms.py`, then deliberately update the snapshot and source hash.
Observe mode never accepts new expectations automatically.

Useful counterexamples: packed fields can load directly; signed-word casts emit
CWDE; zero-extension varies by flags; SETL can fall through into another public's
mask/RET. Shift/OR rotate stays expanded under all three variants.
`aborts` may emit a tail JMP rather than the desired fatal CALL.

## Stack layout across a whole routine

[Water animation](../src/fate/animate_ripple_texture.c) uses one volatile
scratch structure for the loop index, row end, amplitude, origin and final
column. Keeping the initial jumps to the bottom tests preserves the shared
conditions. A plain pre-tested loop can have the right size and still put a
second test at the top. An empty Watcom call between the radius store and
the count update preserves write order on 10.0a. The register constraints
emit no instructions. Test the writes as well as their final values, since
a misplaced count update can leave the same state at return.

For [screen presentation](../src/engine/present_regions.c), a matching
length and frame size initially hid a nine-slot rotation. Grouping the
column cursor and the two inclusive limits fixed the layout. A 16-bit
bank temporary restored the BIOS load order. Computing the high and low
display offsets after the VGA poll fixed the shift order. No register
constraint is needed for the page index.

Matching-decomp 2.5.131 `rank-slices --prefer-stack-layout` isolated the
first non-slot change at function offset `+0x363` in an intermediate
object. The diagnostic uses bound CODE and never changes the object.
Both historical profiles still had to match the entire function and
all 69 OMF fields.

## Register contracts and lifetimes

- Use genuine full-register carriers and narrow inside C when `[ax]`/`[di]`
  formals cause stack passing or RET 4. Byte/word inputs and outputs must model
  preserved upper bits.
- Check actual callee clobbers and result widths. Register-only `#pragma aux`
  declarations are ABI metadata. Empty identities constrain a use: bind the
  final store/comparison when needed. Conservative clobbers can constrain
  scheduling; false clobbers or results are invalid.
- Keep the same identifier in the declaration, `#pragma aux` and calls.
  A macro renaming a blast callee left its clobber declaration behind
  under Watcom 10.0a. The extra saves and restores changed four bytes.
  Check the external name and the caller prologue after any rename.
- Getter/consumer pairs can carry incoming state. Repeated naked getters do not
  preserve a C lifetime across allocation/calls. Scope locals narrowly before
  introducing identities or spills.
- EBP input and modify forms often fail E1122; hidden writes can escape clobber
  tracking. Result-only `modify exact []` does not imply preservation. A verified
  exception is an explicit public EBP result with a genuine getter and bounded
  row, emitting INC EBP/RET. Do not generalize either outcome to other wrappers.
- Hold real values live for natural EBP constant allocation. Truthful full-register
  stages can emit XOR for zero, MOV for literals or INC from a real unsigned
  value plus one; verify the complete caller. A proven case-value argument can
  reuse the switch selector register, while narrowing its local may reload it.
  Meaningful outputs
  can retain fallthrough or avoid a tail JMP. Recheck every affected public:
  multiple macro selectors have truncated the DOS command tail (AC.OBJ instead
  of ACTCLOB.OBJ); consolidating to one selector fixed it.

## Width, arithmetic and DATA views

- Initialized little-endian unions provide defined dword/word/byte projections
  and signed low-word reloads. Volatile unions can retain shared integer/x87
  scratch accesses. Keep full-width wrap unsigned before signed interpretation,
  clamps or stores; widening a local may change allocation.
- In [the sprite effect](../src/fate/sprite_blast.c), `/4r /s /or /bt=dos /fpi87`
  with float scale locals and direct casts to short produces the original
  28-byte frame and three `__CHP` calls. Intermediate long values changed
  the scratch slots. Check the x87 control word and zero-distance case
  in the [fixture](../tools/check_apply_sprite_blast.py).
- Explicit promotion controls operand selection: `(short)(hitag & 0xff)` can
  recover a word load, AH clear and signed promotion. Ordinary signed `/ 32`
  can recover the bias/SAR idiom.
- Character views of whole backing objects permit byte offsets. Typed external
  names may share DATA storage, but aliases, strides and bounds need proof from
  LE virtual extent. A valid machine negative index is not automatically valid C.
  Preserve signed raw OMF addends, e.g. `0xfffffffe` means -2.
- Preserve volatile/interrupt read order and forward overlapping copies.
  Snapshot/memmove semantics may differ. Full ECX shifts with excessive counts
  are undefined C even when the x86 bytes match.
- Tested 64-bit C types fail on Watcom 10.5. A low-word product/divide cannot
  replace signed EDX:EAX arithmetic. Keep hardware/string/segment primitives
  until a defined, exact compiler form is demonstrated.

## Caller-owned frames

Caller-cleaned by-value parameters begin at ESP+4; ESP+0 is the return word
during a real private call. Model a genuine volatile local for an owner word at
ESP+0, or an explicit inherited suffix. Track saves, locals, outgoing pushes and
callee cleanup for each access.

Volatile aggregate parameters can expose field stores; narrow volatile formals
can obtain compiler-created homes. Distinct truthful frame types can still merge
identical publics. Treat this as a layout fact, not permission to invent an ABI.

Poison registers/frame bytes and execute real CALL/RET for original, private
and placed streams. Private success does not prove compatibility with the owner.
Credit an epilogue only against that owner's placed prologue and save/cleanup
contract. Inherited words must come from the caller, not a convenient constant.

## Partial placements and context guards

Freeze complete CODE, public offsets, externals and ordered OMF records,
including unplaced wrappers/returns, zero-length literal prefixes, raw addends
and semantic group/type records omitted by normalized public tuples.
`LEAF_CONTEXT_RECORDS` complements byte and literal-prefix hashes.

Map instruction partitions and continuations explicitly. Preserve registers,
flags, memory order and incoming edges through separated phases. Do not patch
private branches merely to fit a placement. Checked displacement
rebinding is permitted only when the binder verifies the compiler target, maps
it to the original continuation and preserves opcode/width. This includes
existing shared-tail and pointer-loop rules, each with its own proof.
Shared suffixes or merged E8 calls
require checked mappings; include Capstone `BRANCH_RELATIVE` LOOP forms in
transfer checks.

Placed CODE literals need CODE bindings, not DATA offsets. Numeric address
equality does not prove relocation class. Negative tests need valid OMF and the
specific guard diagnostic, not merely any parser exception.

### Generated switch tables

See `player_motion_context.py` and `context_switch_tables.py` for partial placements.
For [video setup](../src/fate/video_setup.c), [the binder](../tools/bind_video_setup.py)
checks five compiler tables in three groups. It derives all slots and
dispatch references from OMF. The parser following the help routine branches
back to the menu's register restores. Compile the group together before
trying to reproduce a tail jump.
Freeze prefix data and every internal fixup; decode only after the checked
prefix. Each CS/EAX dispatch needs an adjacent unsigned bound, no bypassing
transfer and owned targets. Install private tables during private replay and
execute every slot; original targets must not mask a bad candidate.

`LEAF_CODE_SLICES` is relative to the containing public, not the CODE group.
Attribution reports tables separately; verified contiguous tables may precede
one public. Reject gaps, overlaps, missing/wrong-class fixups and nonpositive
sizes. Tables remain data. Partial inline ownership stays unknown unless the
attribution tool explicitly supports and verifies that context.

### Separated NASM ranges

Use `section name align=1 vstart=... follows=...` for physical gaps and retain
original short/near transfers. Register each range in `ASM_SLICES`. Local range
equality does not prove intervening bytes or final placement.

## Stream and replay details

Truthful ordered setup plus a meaningful returned cursor can avoid a tail JMP;
same-callee contexts may still share a tail. Bind all publics for private replay,
check partial/short I/O, actual cleanup and overlapping append order. Invalidate
Unicorn's translated cache after replacing instructions already executed.

State which callbacks are modeled. Execute physical RET/RET-n, poison clobbered
arithmetic flags while preserving control flags, and verify owner return/stack
behavior. Keep C semantics separate: the byte-identical signed `panel_top`
mutant still had overflow/shift UB. Snapshots, behavior, exact placements,
whole-image verification and attribution establish different properties.
