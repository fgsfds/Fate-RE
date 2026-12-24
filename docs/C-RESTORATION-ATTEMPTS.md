# Unresolved C restoration attempts

## Stack allocation and interrupt state

Bind an incoming stack pointer with `value [esp]`. For `stackavail`, omit
`/or` to avoid saving a temporary before reading ESP. With a compiler-owned
frame, use the Watcom 386 allocation convention in `c_runtime_main.c`.
The ESP clobber lets Watcom save and restore EBP and copy the new stack
pointer. In `spawnve` the explicit frame already owns both allocations.
Declaring an additional compiler-managed frame expands 766 bytes to 921.
For interrupt enable, both 10.5 and 10.0a add CLD to the intrinsic.
Keep STI to preserve the direction flag.

## Sequence startup and sector panning

Watcom 10.5 emits a 1,017-byte `start_sequence` body. At offset `0x355`
it moves EBP into EAX before loading EDX from the stack. The target loads
EDX first. Register accessors, named argument temporaries, volatile reads
and alternate optimization options did not recover that order. The 10.0a
body is 1,025 bytes with earlier differences. Keep the exact implementation
until the whole call sequence matches.

An EDX accessor that reserves EAX while loading the X displacement forces
the sprite slot out of DX and adds a stack reload. A promoted slot temporary
did not prevent that spill. Using EBP as a parameter in a two-argument
accessor triggers a late E1122 even when the initial summary is clean.

The 310-byte 10.0a sector panning implementation remains the control.
Hoisting the clock, introducing loop aliases and switching 10.5 optimization
profiles did not reproduce it. The bundled version still needs 78 inline
bytes. Explicit range checks on the shifted sector tag either duplicate
the switch bounds check or leave the clock load ahead of it. The 10.0a
object tests the shifted word against 11 once, then loads both clock
values before the indexed jump.

## Emulator frame bindings

Watcom 10.5 can print a clean summary and emit an object before reporting
`E1122` on a pragma that modifies EBP. Discard that object. The working
[register bindings](../src/runtime/emureg.h) use EBP as a return value and
preserve each field in EAX or AX during the copy. The in-place address
calculation in FXCH still becomes two ADDs in C. The indexed LEA and three
memory exchanges remain inline.

## Emulator control reset

The Watcom probe rejected EBP as a parameter register. A register accessor
compiled, but introduced three EBP-to-EAX copies and omitted the original DS
overrides. The control-word stores remain in assembly.

## DOS read frame increment

Watcom rejects an EBP-modifying register binding. The surrounding stack updates compile exactly; the EBP increment remains assembly.

## Text-write count store

Ten frame-relative C variants failed in Watcom with internal compiler errors. The count store remains inline.

## Text-write source cursor

The source store matches in C. Replacing the count store in the same function changed code generation or triggered a Watcom compiler error in probes, so it remains inline.

## Text-write chunk resets

Frame-relative C accesses reproduce the saved input count and cursor reset after successful writes.

## Video adapter results

The original result loads match C return constants. BIOS calls and hardware probes retain their existing implementations.

## Video ROM scan updates

Register-bound frame access reproduces the cursor, remaining length and local updates in both scan paths. The existing signed loads remain separately verified.

## Presentation plane masks

The four constant plane masks and the capture byte widening compile to the original register instructions.

## Text scroll count

Register-bound word operations reproduce the original partial-register load and subtraction, followed by the full-register increment. Both DATA relocations are checked.

## Packed-pixel alignment

The alignment mask and decrement match. The intervening subtraction uses a different instruction encoding and remains in assembly.

## Presentation row limits

A register-bound subtraction emits the original LEA instruction. The following comparisons remain in assembly.

## Presentation timer ticks

The compiler emits the original increment or decrement and low-byte test. Branches remain separately verified.

## Presentation byte widening

A register-bound unsigned mask reproduces the six-byte EDX widening instruction. The existing byte flag loads retain their own relocation checks.

## Presentation queue flag loads

Watcom reproduced the indexed byte load with the original register allocation. The byte return type also reproduces the high and low masks. Subsequent branches remain in assembly. The verifier checks the DATA relocation at each placement.

## Presentation queue offsets

The shift-and-add expression reproduced the original register sequence with the size-oriented default optimization. Other optimization settings produced multiplication or address arithmetic variants.

## Presentation copy counts

The compiler emits the low-bit test and logical dword shift. The selected instructions retain the flags consumed by the existing branches. Watcom memcpy intrinsics generated a different repeat prefix and were not adopted.

## Presentation row copies

Watcom reproduced both indexed address loads with EDX and EBX index variants. The verifier checks both data relocations and the arithmetic instructions at each placement.

## Interleaved planar pixels

The compiler emitted exact byte loads and destination stores. Grouped evidence records preserve each placement and source pin.

## Planar pixel packing

Byte-pair unions generated the original high and low register loads. The compiler also reproduced the shifts, pointer advances and loop decrements. A full-word union draft used stack temporaries and was discarded.

## Planar page width calculation

Watcom generated the signed shift followed by the unsigned shift. The four placements retain intervening register updates and the carry-dependent branches.

## Planar capture reads

A direct return generated a tail jump. Returning the eight-bit capture color retained the original call sequence. Both placements use the verified call prefix.

## Capture buffer writes

Watcom produced the same 19-byte call sequence at all five full-buffer sites. The verifier checks the buffer and runtime write fixups at each placement.

Five capture flush paths share the verified seven-byte C prefix. The original conditional branches retain the comparison flags.

The VGA palette index and limit match seven bytes of the size-independent Watcom function prefix. The boolean return suffix is excluded, and the original branch into the comparison remains intact.

VGA palette initialization and component capture match 26 bytes. Marker builds identify one port instruction in each C helper, and the linked executable matches.

The plugin fragment search found six graphics cursor adjustments matching the existing Watcom C helpers. Reused their six-byte prefixes and verified the full executable.

Legacy capture scaling matched the three-byte LEA under the size-optimized Watcom profile. The compiler return is excluded from the placed slice.

Legacy capture dimension loads matched eleven bytes after binding both display globals. The linked executable remains identical.

Legacy screen capture geometry matched seven bytes with no fixups. Corrected the retained assembly span offset after the first verification rejected it.

Verified the DPMI release selector move against the ordinary and marked objects. Two inline bytes moved to C.

Verified four DOS buffer allocation register-move bytes as native C. A service-number argument variant changed the emitted code and was rejected.

Verified native stream buffer loading and heap backing address calculation. Six inline bytes moved to C. Earlier variants changed register scheduling and were rejected.

Compared nine planar count and read bytes and two patterned-tail mask bytes against ordinary and marked Watcom objects. The alternate direct count expression produced LEA and was rejected.

Matched two graphics register constants against the compiled text font setup. Ten bytes moved from standalone assembly.

Matched three signed local loads using the verified span drawing C output. Twelve bytes moved from standalone assembly.

Matched the text scroll frame setup and destination move using the verified graphics line setup C output. Six bytes moved from standalone assembly.

## Scroll window frame experiment

A separate C variant kept direction and count in registers and delayed the direction test. Watcom 10.5 emitted 445 bytes, compared with 421 for the existing draft. It used a different stack frame and yielded no additional verified spans. The variant was discarded.

## Runtime fragment searches

The DOS seek high-word load and filename space loop already have C owners. Duplicate claims were rejected. A search of runtime objects also found graphics mask matches supplied by inline instructions. These do not reduce total assembly. The signed line argument load was independently verified as compiler-generated C.

## Line arithmetic opcode prefixes

A Watcom sweep of six distinct inputs produced four code outputs. Post-increment stores matched both opcode prefixes. Indexed and volatile variants changed the instruction sequence. The accepted prefixes are verified in the linked image.

## Graphics byte appends

A 12-variant Watcom probe produced one code output for a byte append. The compiler emitted the required store and increment. A broader search initially used the wrong source-path prefix and returned no ranges. Correcting the prefix exposed two additional matching argument sequences.

## Graphics line opcode emission

A 24-variant Watcom probe produced 12 distinct code outputs from 18 distinct inputs. The post-increment pointer form matched 12 bytes of the rotate and conditional jump emission. Indexed and volatile forms yielded shorter matches. The accepted helper is verified in the production image.

## Text-row BIOS page layouts

A 16-source Watcom sweep produced six distinct code outputs. The accepted variant binds the signed page load to EDX and supplies seven additional bytes. The first two runs failed because the scratch sources declared a local after statements. Moving the declaration to the start of the block resolved the compiler error.

## Graphics row measurement

The original caller consumes the full EAX result of the row measurement routine. A short return declaration added an extra sign extension. The full-register declaration matches the original call and preserves the linked image. Directly repeating the width expression produced a longer caller.

## Banked cursor instruction encodings

A 48-case Watcom probe varied expression form and optimization for the remaining 16-bit increment and 1024-byte advance. No variant emitted the required first instruction. The original encodings remain in place.

## Compiler identification

The bundled compiler is verified as Watcom 10.5. The original game compiler remains unconfirmed. Watcom 10.0a also matches selected modules, so matching output alone does not establish the original version.

## Byte-pixel copy intrinsic

A Watcom C draft using the memcpy intrinsic produced 11 bytes for the
9-byte segmented copy. It saved and restored EDI and emitted REPNE MOVSB
instead of the original REP MOVSB. The original placement remains unchanged.

## Planar tail mask

A direct unsigned C shift produced a 22-byte function with a widened
immediate and shift. The verified 19-byte placement retains the register-bound
shift and VGA operations inline.

## Graphics register operations

Moving the CGA row subtraction, byte-blit count doubling and even-plane
selection into C changed the compiler's private code context. The pinned
context checks rejected each trial. The original operations remain in place.

## Initial text attribute shift

Moving the initial EDI shift into C changed the register allocation in the
following palette loop. The exact comparison first differed at offset 0x64
in `reset_text_display_`. The original shift remains inline.

## Palette component extraction

Moving the blue component mask and shift into C changed the palette upload
stack layout from EBP-16 to EBP-8. The original inline extraction remains.

## Display adapter high-byte clearing

Watcom 10.5 did not preserve the verified `set_hercules_mode` placement
when the `xor dh,dh` helper was replaced with an unsigned-byte cast, a
register-bound zero assignment, or a union byte assignment. The exact linker
first rejected `vidmode.obj` at `0x95893` in each trial. A byte cast in the
three `bit_in_cx` callers likewise failed the `vgapix.obj` check at `0x956e0`.
The original helpers remain in production. Retry only after identifying the
emitted instruction or scheduling difference in the affected objects.

## Graphics line clipping branch order

A Watcom 10.5 scratch matrix tested changes to the outcode comparison order,
return operand order, zero test and outcode widths. The current 333-byte
candidate retained the best straight-line instruction alignment score of 168
bytes. Other variants scored 66–163 bytes or tied. This diagnostic excludes
branches and relocation fields and does not measure production coverage.
Keep the existing source and its verified placement map until a variant
improves exact placement and passes the clipping comparisons.

## Signed integer conversion model

The [research model](../tools/tests/fixtures/extend_integer_model.c) matches the
original output and preserved registers on 20,100 boundary and randomized
inputs. Its compiled instruction sequence differs from the historical entry,
so the model is not linked into production. The [comparison](../tools/check_extend_integer_model.py)
compiles it with Watcom 10.5 and runs both implementations in Unicorn.

## Float widening research model

The [plain C model](../tools/tests/fixtures/float_widen_model.c) reproduces
the historical bit conversion, including negative zero and the unusual sign
behavior of small subnormals. It is a research fixture and contributes no
production coverage. The existing widening implementation remains in place.

Run the [compiled-model comparison](../tools/check_float_widen_model.py)
with the pinned demo executable.

```powershell
python tools/check_float_widen_model.py $original
```

The comparison covers 105,120 boundary and randomized bit patterns. It checks
both result words against the original, with the model compiled by Watcom
10.5. Replacing the existing inline instructions still requires exact
instruction placement and ABI verification.

The pinned Watcom 10.5 probe replacing `rotate_low()` with
`in_eax((eax_value() >> 4) | (eax_value() << 28))` produced 99 CODE bytes.
The matching implementation produces 86. The compiler uses separate shifts
and an OR, and saves EBX. A C local for saving ECX around the subnormal loop
produced 96 bytes, or 102 with a volatile local. Keep the current register
bindings until a candidate reproduces the original bytes and ABI.

Pinned Watcom 10.5, normally `/4r /s /or /bt=dos`, windowless DOSBox.
Keep only failed shapes that change the next useful probe. Logs and variants
stay in ignored `work/`; remove entries when fixed. See
[compiler techniques](WATCOM-IDIOMS.md) and [source references](BUILD-SOURCE-REFERENCES.md)
before repeating a matrix.

## Common compiler boundaries

- **Sector activation.** With the ceiling condition included, direct access
  through a 40-byte sector structure changed the index register at +14
  for the tags or +113 for the wall bounds. Each isolated substitution
  preserved length but changed five bytes. Binding an extra copy to EAX
  or EDX before the array subscript did not fix both sites. Recheck after
  extending the lifetime of the sector index through the animation calls.
  The typed four-byte registration slots already match in the sound switch.

- **`log2_one_plus` standalone C wrapper:** With `/4r /s /or /bt=dos`, a wrapper
  around `add_extended_stack` emits 24 bytes ending in RET; the original 25-byte
  entry preserves EAX and falls through into `log2_multiply`. Do not register it
  alone; a future C attempt must preserve the shared entry/fallthrough. Evidence:
  `work/log2-one-plus-probe/`.
- **Wide products/shifts:** encounter spawn, `rebuild_view_angle_table`, save
  preview and wall occlusion need EDX:EAX IMUL/SHRD. Watcom rejects tested
  `__int64`/`long long` forms; narrow products lose EDX, split shifts emit
  SHR/SHL/OR, limb carry emits CMP/SETB plus ADD instead of ADC. Find a supported
  wide idiom first. View-angle also retains ADD ESP,8 to discard two locals
  before the shared graphics epilogue; product fixes do not remove that cleanup.
  `work/encounter-width-nov27/RESULTS.md`,
  `work/viewangle-next/NOTES.md`, `work/preview-mul-research/evidence.json`.
- **Presentation byte copies.** The complete presenter matches with the
  same 15-byte inline kernel as the masked sprite pass. A Watcom 10.5 C byte
  loop generated `85c97409498a0747880646ebf3`. The older isolated C controls
  reproduce the odd-byte test and the dword shift but omit the surrounding
  carry and pointer dependencies. To replace the kernel, reproduce the
  complete copy and its register effects at all eight sites.
  `work/present-copy-sweep/sweep.json`.
- **`loadtables`:** remaining IDIV consumes signed EDX:EAX. A 32-bit shifted
  numerator loses the high word; seek a same-version `divscale30` idiom.
  `work/loadtables-next/NOTES.md`.
- **CL counts:** plane texture shifts, menu masks, slope reciprocals, float
  truncation and unsigned-to-float rotate add AND ECX,0xff for byte counts
  (also `_rotl/_lrotl`). Full ECX can match with undefined C; explicit &31 changes
  bytes. Preserve hardware masking, live CH and degenerate-wall out-of-range
  counts; check both truncation entries for merged tails. `work/ceiltail-next/`.
- **Sign branches:** crusher distance, `getangle` and `initksqrt` C forms use
  JGE rather than JNS, or labs emits CDQ/XOR/SUB. Require a defined TEST/JNS/NEG
  witness before another whole trial. `work/engine-inline-next/notes.md`.
- **EBP boundaries:** tested proximity-sight (`cansee` callers), DOS parser cursor,
  descriptor writer and the 65-byte player-projectile rewind fail E1122 or save
  EBP and shift ESP loads. The flat model forbids EBP clobbers; keep the rewind
  in assembly. Evidence: `work/projectile-rewind-probe2/prjrewd.obj`.
  Public EBP results have specific verified exceptions; see the technique guide.
- **Packed-pixel ES:EDI access:** `read_mono_pixel` and a C write-mask helper
  fail Watcom 10.5 with E1122 in the flat model for far-pointer and `__segment` forms;
  direct byte-register parameters spill to the stack. An ES-based pointer still
  emits 26 bytes vs 15: Watcom saves GS, addresses through GS, and computes the
  shift in EAX instead of CL. A retry needs a fixed ES:EDI access and byte-width
  shift idiom. `work/read-mono-pixel-candidate/read.log`,
  `work/read-packed-pixels-cprobe1/readpix.log`,
  `work/and-mask-c-probe/GFBITSC.LOG`.
- **Route shared-frame dispatcher:** `aborts` does not make `void(void)`
  compatible with `void(long)`. GetSP copies ESP to a GPR; explicit ESP formals
  fail E1122, and condition plus JMP expands the six-byte JE. Resolve the
  type-compatible frame interface first.
- **`fldcw`:** A `/4r /s /or /bt=dos` C if/else merged the mutually exclusive DS
  stores, yielding 57/64 bytes; the first mismatch was the branch displacement
  at +0x12. Next test a truthful volatile/order constraint that keeps each store
  within its branch. `work/fldcw-c-probe/fpu1ar.obj`.

- **Player initialization EBP zero:** a six-live-value initializer preserves
  the real inputs but caches the index in EBP, then emits XOR EDX and a DX
  field store instead of EBP. Nine bytes remain ASM. Next recover index and
  return-value lifetimes together; do not use unsupported EBP formals.
  `work/board-player-final-next/code.txt`.

- **Input/table reset control:** partial-byte zero clears still allocate BL/BH;
  the table next index uses INC ESI rather than LEA EBP. Next constrain the
  real zero word before its byte clears and preserve next-index lifetime across
  both table stores. `work/board-initial-state-next/bdinit3/bound.txt`.

- **Final board snapshots:** aggregate assignment emits three MOVSD instructions;
  typed volatile copy loops still use scalar loads/stores even with ESI/EDI/ECX
  constraints and `/ol`. REP stays ASM. Next inspect supported block-copy
  intrinsic contracts before another probe, preserving volatile order and DF=0.
  `work/board-position-copy-next/trial2/bdcopy.txt`.

- **`__MemAllocator` success slice:** Ghidra recovered the 75-byte list-split/unlink path, but Watcom's C public begins with a frame and register moves instead of the live-register entry bytes; `__declspec(naked)` is unsupported and declaring EBP modified fails E1122. Do not retry this mid-function ABI as a standalone public; model the full entry/DS contract or use a placement with a verified owning prologue. `work/memallocator-ghidra/`, `work/memallocator-candidate/`.
## Runtime, DOS and audio

- **`step_cga_up` (31-byte body):** C return type `unsigned short` is rejected for `[edi]` (E1121); a pointer/union
  overlay emits 36 bytes and saves EAX/EDX, while the target operates on DI,
  preserves upper EDI, and saves only EBX. Further C trials need a credible way
  to hold the bank bit in EBX and keep low-word operations in EDI.
  `work/cga-step-cprobe5/`.
  Headless Ghidra decodes all ten instructions, but its default `void(void)`
  prototype yields an empty C body; model the DI/EDI register ABI before using
  that pseudocode. `work/ghidra-cga-step-headless/`.


- **`arctangent` (182 B, zero LE fixups):** C drafts do not match; the
  CH-preserving version emits 169 B and starts with `push ecx` instead of
  `push edi`. Retry only after resolving the register/stack-home mismatch.
  `work/arctangent-cprobe1/probe5.log`, `probe7.log`.
- **`configure_text_rows_in_text_mode` (324 B):** three C layouts emitted
  334–361 B; the closest is 340 B and first diverges at +9 in default-row
  branch layout. Revisit only with a control-flow layout hypothesis.
  `work/text-mode-rows-probe5.log`.
- **`bitmap_rectangle_size_` (63 B):** Replacing `INC EBX` with C `long`
  arithmetic emitted 65 B with an extra `MOVSX EBX,AX`; removing the BX
  constraint emitted 62 B with a different width carrier. Keep the assembly
  helper until the full-width EBX value can be modeled without changing code.
  `work/bitmap-rectangle-c-probe.log`, `probe2.log`, `probe3.log`.

- **`pack_single` (127 B, zero LE fixups):** Three readable C forms emitted
  157–168 B; the closest still starts with different saved registers and
  replaces carry-dependent rounding plus `SHRD`/`RCR` packing. Retry only with
  a concrete register/flag idiom for those operations. `work/pack-single-probe*.log`.
- **`allocate_dos_buffer` direct C pointer parameters:** Watcom addresses caller parameters from ESP, producing 56 bytes instead of the exact 54-byte EBP-based span; the first mismatch is at +0x1e. Keep the verified EBP-based pointer-load helpers unless a frame-compatible C ABI can preserve those bytes. `work/alloc-dos-probe-cargs/comparison.json`.

- **Register-zero ordering:** C argument binding in `setbrightness_` moves EBX/ECX clears before `OUT dx,al`; replacing its returned EBX zero also shortens a branch. In `shutdown_video_engine_`, replacing a single free-argument move caused a hoist across the null check. Compiling the whole cleanup loop with typed pointers, `outp` and a full-width EAX binding now matches both Watcom versions.

- **`fst_sti`/`fstp_sti` register copies** (loaded `0x69106`/`0x69156`, raw
  `0x8e706`/`0x8e756`): 26-byte copy spans have no fixups; the parent handlers'
  tag-table fixups are outside them. Three Watcom C forms either hoisted the
  destination base into EDX and reused ESI for values, or added EAX/EDX setup.
  Preserve both live indices and seek direct EBP+index lvalues. Probe evidence:
  `work/fpu-register-copy-probe/`, `work/fpu-register-copy-probe-v2/`,
  `work/fpu-register-copy-probe-v3/`.
- **`current_fxam_address`:** replacing the 4-byte inline LEA with C base-plus-index
  expands `fpuentr` from 106 to 120 bytes; pointer indexing still emits two
  instructions and grows it to 108. A retry needs a different C expression for
  `[ebp+edi+0x1c]`. `work/fpu-fabs-native-lea/`, `work/fpu-fabs-native-index/`.
- **ST(i) arithmetic wrappers:** a C body bound directly to EBP fails E1122;
  the EBP getter plus pointer arithmetic splits the LEAs and reuses EAX for the
  duplicate destination, while indexed-byte syntax omits EBP. Retain the exact
  inline LEAs unless a different Watcom register constraint is found.
  `work/sti-reg-c/`.
- **`double_to_float`:** Plain C with explicit EDX:EAX limbs compiled to 110 vs 76 bytes; `register` did not change allocation, and the first instruction still saves ECX instead of EBX. Rework register/carry lifetimes before retry. `work/double-to-float-cprobe/targeted-validation.json`.
- **`floor_extended_to_int32`:** the 122-byte C draft first diverges at +1 (`push ecx` vs `mov bh,[eax+9]`), then uses separate exits and SHR/SHL where the target uses carry-coupled saves and SHLD. No full-C retry is justified without a defined SHLD idiom and register-lifetime solution. `work/floor-extended-ghidra/`, `work/floor-c-candidate/`.
- **`evaluate_polynomial`:** Three C-body drafts with narrow inline primitives (register getters, parameter use, volatile home frame) emitted 110, 116, and 133 bytes vs 82; the last first diverges at offset 0 (`push ecx` vs `push ebp`). Park equivalent loop rewrites until a distinct prologue/stack-home strategy is demonstrated. `work/poly-evaluate-cprobe1/`, `work/poly-evaluate-cprobe3/`.
- **`scan_byte_pixels_right`:** The three-register C body with CLD/REP helpers is 26 vs 22 bytes; it uses alternate MOV/SUB encodings, ADD ECX,2 and TEST DL,DL, then duplicates the shared scan suffix. Retry only with a demonstrably shared branch tail and exact setup, without restoring the full routine as inline assembly. `work/scan-byte-right-cprobe1/`, `cprobe2/`, `cprobe3/`.
- **`read_byte_pixel`:** The `/4r` C return draft is six bytes, but emits XOR AH,AH as `30 e4` where the target uses `32 e4`; the ES:[EDI] load needs one explicit segment-aware primitive. A retry needs a C idiom that changes the XOR encoding. `work/read-byte-pixel-cprobe1/`.
- **Pixel callbacks (`plot_xor`, `plot_or`, `and_byte_pixel`, `replace_byte_pixel`):** targets are one ES:[EDI] operation plus RET (4 code bytes each). Explicit ES:EDI far-pointer binding fails E1122; an ES-based C pointer adds segment saves/restores and RET 4 (18 bytes). Keep these in assembly unless a fixed-register C form avoids that ABI setup. `work/pixel-cprobe1/`–`cprobe3/`.
- **`reset_emulator` stores:** the three DS word stores are a 21-byte prefix. Plain C emits 19 bytes but omits DS overrides; DS-based pointer forms emit 35/33 bytes with segment setup and LEA offsets. Full routine has a CODE fixup at +0x17. Retry only with a frame-free form preserving direct EBP displacements. `work/reset-emulator-cprobe1/`–`cprobe3/`.
- **`partial_remainder` zero predicate:** a standalone C test emitted 27 bytes and
  branches to a local return-one block, not the original 18-byte fall-through
  guard. Test the complete dispatcher with its original tail before slicing.

- **`sine_extended`:** C emits `XOR ESI,ESI` (`31 f6`) instead of the original
  `SUB ESI,ESI` (`2b f6`); leave it in assembly. Keep cosine/tangent wrappers
  in separate objects because Watcom merges their shared call tails.

- **Heap marker range (`expand_separate_heap`):** diagnostic markers overflow
  backward conditional rel8 branches; widening supports only unconditional JMP.
  The 175 bytes remain unattributed. Test smaller diagnostic units without
  changing contiguous production placement. `src/runtime/near_heap_growth.c`.
- **`write_vga_palette`:** Under canonical `/4r`, the C loop is 32 vs 27 bytes and starts with `push ebx; mov ebx,256`; the labeled inline-loop draft is 28 bytes and starts `mov edx,0x3c8` before XOR, then uses `mov ecx,0x100` instead of `mov cx,0x100`. Retry only with a distinct counter-lifetime/ordering strategy. `work/write-palette-cprobe4/`, `work/write-palette-cprobe5/`.
- **`read_two_bit_pixel`:** With one ES:[EDI] load, C emits 27 bytes using a stack argument; the routine ECX ABI reduces it to 21 but adds `AND ECX,0xff` and moves `SUB CL,6` before the load. The target is 15 bytes; preserve byte-count width and load order. `work/graphics-pixel-read-ecx-20261211/`.
- **`setuphlineasm4_`:** rotate remains shifts/OR and masking expands MOV BL,AL. Need isolated string, rotate, and partial-write idioms.
- **`step_interleaved_up/down`:** [di] definition parameter is ignored, adding
  stack load, TEST and RET4. **`report_stack_overflow`:** C saves EDX; noreturn
  fails E1169, aborts uses JMP and the intrinsic keeps an extra RET.
- **`check_stack_space`:** first C draft is 35 vs 30 bytes; it saves EAX through
  EDX, copies ESP to EAX, and uses a near JMP instead of the short JE/RET edge.
  `work/check-stack-space-candidate/`.
- **`select_bitmap_or`:** plain C pointers emit DS-indirect stores and unadjusted
  code values; `_STACK`-based pointers emit GS setup/store. A native retry needs
  SS absolute stores and the `-0x10000` code addend. `work/select_bitmap_or_probe.txt`.
- **`extend_integer`:** unsigned in-place magnitude and a 32-bit exponent reduce
  Watcom output to 68 bytes, but it still saves ESI before the target's `mov
  ebx,edx` and misses the 70-byte span. The sign branch keeps extra register
  state live; see `work/fld-m32real-full/FPUIMM.LOG`.
- **`strcpy_`:** Correcting the prior multi-character `'\\0'` literal to `'\0'` and
  constraining the byte temporary to CL reduces the C probe to 33 vs 31 bytes.
  Control-flow shape agrees, but Watcom keeps the return pointer in EBX instead of
  saving EAX; first mismatch is `PUSH EBX` vs `PUSH ECX` (`work/strcpy-cl-hint-20261211/`).
  The native `strcpy` intrinsic emits a 21-byte LODSB/STOSB loop, not the target's
  paired copy (`work/strcpy-intrinsic-20261211/`). Resume only with a new pointer-
  lifetime/register hypothesis. **`strcat_`:** scalar C
  loses ES preservation, REPNE SCASB and pair copy; retain the string-operation ABI.
- **`fill_byte_pattern` / `fill_dword_pattern`:** C adds saves/tests and expands
  ROR. Combining both routines in one `/4r /s /or` object, with a public or
  static helper, still starts each span with `PUSH EBX` instead of `OR ECX,ECX`
  and retains an external self-relative call fixup. Revisit only with a different
  linkage or code-generation approach; evidence: `work/fill-pair-static/comparison.json`.
- **Map-loader dword fills:** `memset` selects STOSW/STOSB or indexed C stays
  scalar; recover REP STOSD with dword count and original live registers.
- **`copy_driver_record`:** far C chooses GS/scalar copy and extra fixup;
  intrinsic uses a helper instead of LDS, segment saves and REP MOVSB.
  **DTA transfers:** /or uses dwords+tail; /os uses REPNE MOVSB and saves EDI,
  versus original REP MOVSB.
- **DOS environment selector:** word form adds 66h, dword form hits E1156,
  hand operand shifts the fixup two bytes. Preserve exact segment operand fields.
- **Timer vector/DOS paragraphs/real-mode audio services:** C removes dead
  alignment after JMP; aborts does not eliminate the else jump. Allocation also
  needs INT31 carry consumed directly, whereas C materializes it via SBB.
- **Startup option prefix:** argument+1 hoists INC EAX before the keyword-table
  load at 0x375a5. Stage addition inside the actual call expression.
  `work/byte-stage-next/parser-pointer-rejected.*`.
- **Audio byte-copy/command setup:** copies choose 88 /r instead of 8A /r;
  literals cross LFS. Preserve encoding and segment-load order with real
  lifetimes/clobbers. `work/byte-stage-next/`, `work/literal-stage-next/`.
- **PCM input and output** — Both complete members now match the
  [SOS assembly survey](BINARY-DEPENDENCIES.md#reproducing-the-library-survey).
  Keep the restored C and the original register operations. Skip further
  instruction selection searches for the hand-written mixer bodies.
- **PCM input** — Use `/3r /s /bt=dos` for the entire mixer. Read the incoming
  short into a union and constrain its replacement byte to AH or BH.
  Convert the sample to `unsigned short` before passing it to a full-width
  EAX parameter. The 16-bit signed multiply reads AX. Convert the doubled
  high word back to signed long in C. With `/4r` the zero extension becomes
  a mask or a clear and move. Direct C forms for the single-byte source
  step, left sign extension and unsigned bias still emit `INC`, `CWDE` and
  a high-byte XOR. The register copy and doubling use different encodings.
- **PCM output** — Plain pointer increments match with `/4r /s /bt=dos`.
  Adding `/or` schedules some increments before the second channel access.
  Advancing the mono byte output by one in C gives `INC`. The unsigned bias
  still narrows to XOR AH/BH with `/3r`, `/4r` and `/5r`, even with full-width
  register constraints. Union copies choose 88 e3/88 f8 over 8a dc/8a c7.
- **Recycled stream flags/heap rounding:** casts and DI binding still widen
  OR DI,3; rounding moves the DL byte mask to CL and adds ECX saves. Need a
  truthful partial-register form retaining the following wide value/save set.
  A DI-return identity plus an explicit `unsigned short` cast still emits
  `OR EDI,3`, leaving a 167-byte public against the 168-byte target. Carrying
  the mode through an `unsigned short` local instead adds register shuffling
  and grows the public to 185 bytes. Retain the exact `OR DI,3` auxiliary until
  a probe demonstrates a genuine partial-register lifetime. Evidence:
  `work/stream-di-probe/`.
- **Printf decimal/literal byte:** /3r /s chooses MOVZX or EBX temporary instead
  of zero EDX then load DL; literal staging extends EBX across callback setup.
  Recover low-byte value and zeroing at the actual use.
- **Fixed-point formatter/value converter:** /3r /s copies EDX to EDI across
  the sign test, or ESI to EAX before the type load despite volatile. Keep the
  original input live through its first store/field read.
- **DOS spawn/CD lead-out:** spawn loads buffer into EAX instead of adding a
  stack operand to EDX; lead-out ADD crosses EBX clear despite equal size/LE.
  Tie operand/push order to actual values.
- **Signed integer-to-float wrapper:** C emits TEST/near rather than OR/short.
  Analyze signed and unsigned entries together: a one-wrapper Ghidra span misses
  the returning CALL and later sign-bit OR.
- **IPX initialization:** ES modification fails E1122. Keep INT2F boundary;
  the tried EBX identity disrupts peer-ID partial sums at 0x41804.
  `work/serial-init-next/compiler/joint4.report.json`.

## Engine, palette and graphics

- **`nextpage_` remainder (loaded `0x4b496`, raw `0x70a96`):** C owns the exact
  54-byte clock-aging slice and adjacent 25-byte frame-state update; all ten LE
  targets and both clock calls match. The remaining 1,576 bytes still include
  Fate's software framebuffer and multi-backend presentation. Keep the pinned
  Witchaven II `ENGINE.OBJ` as a temporary code-generation oracle, not a
  drop-in implementation. Evidence: `work/nextpage-clock-tail-exact/`.

- **Pinned Vanilla Duke `nextpage()` source trial:** the source is hash-verified
  against revision `05ba48edb2da5b3256736039b03a853e1ea0ceef`. A standalone
  Watcom 10.5 compile produces 784 CODE bytes for Fate's 1,655-byte public.
  Its six-byte register-save prologue matches, and the page-flip wait loop has
  matching instruction sequences, but the trial omits Fate-specific backend
  paths. Exact relocation binding stops at the source's `_permtail` state, so
  no C coverage is credited. Do not retry as a whole-unit replacement; port
  the missing Fate control flow before seeking exact spans. Evidence:
  `work/nextpage-original-source-sweep/`.

- **`interact_with_sector_sprites` distance:** three C forms fused/reordered loads and emitted JGE instead of JNS. Keep the EAX/EDX/ESI lifetimes and probe TEST/JNS separately. `work/sprite-interaction-probe/`.
- **Encoded raster lookup:** integer-address C adds SUB; negative pointer indexing matches but escapes object bounds. Keep the palette load as one six-byte Watcom auxiliary; setup patches the operands at `0x74994` and `0x7499c`. `work/mspritevline-c/`.

- **clip_graphics_line whole-function draft:** Watcom emitted 318 bytes for the
  349-byte span; the size guard stopped before byte/fixup comparison. No exact
  subset is established. Revisit with explicit C slices and the eight typed LE
  pointer sites. work/clip-graphics-line-c-probe/gfxclip.obj.
- **`dispatch_device_line`:** the 182-byte draft first differs at +0x35; its first 52 bytes match. A `register int dx` retry still loads `[ebp-4]` into EAX instead of EDX. Keep the 129-byte tail in ASM; next test an addressable `dx` lifetime with the original 44-byte frame. `work/device-line-c-research/register-x-delta/comparison.json`.

- The [masked sprite sort](../src/engine/drawmasks_projection.c) matches
  with the usual copy helper clobbers, a separate status subtraction
  and a temporary EAX constraint on the second sprite index. The constraint
  emits no code. The exit branches to the paired translucent column's
  stack restore through an external OMF symbol. The original declaration
  and compilation unit remain open.
- **Ceiling and floor scans** are [solved together](C-RESTORATION-PROGRESS.md#ceiling-and-floor-spans).
  The split panning code changed shift scheduling and branch distances.
  Keep both complete functions in the same object so Watcom can share
  the timer call and epilogue. The earlier split controls are retained.
- **Sector panning** is solved with [Watcom 10.0a](EXACT-BUILD.md#optional-watcom-100a-modules).
  The complete short-index loop and switch produce all 310 bytes. Watcom
  10.5 reloads the clock for more cases and emits 292 instruction bytes
  instead of 262. Keep the bundled fragments for the 10.5 build.
- **Slope length exponent:** C splits SUB BL,44h/JGE into CMP plus late SUB;
  unsigned range form clobbers live AL. Reuse subtraction flags with EAX intact.
  `work/dsh-next-slope-branch-recheck/RESULTS.txt`.
- **`initksqrt` upper error:** error+delta+1 splits LEA [EBX+ESI+1];
  reassociation changes live ESI and the whole Newton model loses ESI/ECX roles.
  Seek a biased LEA or source-backed lifetime change. `work/sqrtinit-next/ordinary.c`.
- **PCX palette flush:** buffer offset moves EDI to EAX, next offset to ESI.
  Preserve EDI through flush and the capture-frame descriptor load.
  `work/pcx-palette-next/pcxpal2.dis`.
- **Whole palette search:** min-based C changes the frame at +6; making red
  addressable restores a push but disturbs later bounds/allocation. Recover
  five-slot frame and query lifetimes together. `work/palette-whole-c/`.
- **Palette stack arithmetic/buckets/weights:** C loads four stack ADD operands
  into temporaries, splits biased LEA into ADD+LEA, or spills weight before
  PUSH ECX. Preserve direct operands and real green/blue iteration lifetimes.
  `work/palette-next/partial.c`, `work/palette-distance-next/iteration.c`.
- **Display-page/palette-clear alignment:** C tests BL/AL after copying EDI;
  palette zero preservation also disturbs EDX. Need full-width EDI tests retaining
  fill/count. `work/palette-clear-control/rawvalue.c`.
- **VESA draw page:** compiler reuses an earlier EBX zero; clobber recovers
  clear but changes protected-mode pointer test to memory compare. Model both paths.
- **VESA page-table loop** (`initialize_vesa_mode_middle+0x1b6`, loaded
  `0x43f8f`, raw `0x6958f`): default-flags `while`, explicit-`goto`, and
  volatile-count probes changed entry allocation and shifted DATA fixups from
  `+4/+0xd/+0x13`. Retry only with a truthful ABI preserving EAX/ESI and access
  order; see `work/vesa-page-loop-probe/`.
- **Ripple/`plotpixel`:** ripple adds EDI for ESI-scaled index; barriers/memcpy
  grow it. Pixel consumed-EAX forms spill or change prologue; memset calls a
  helper. Keep actual index/color through the store. `work/ripple-next/RESULTS.md`,
  `work/dsh-r1-pixels/RESULTS.md`.
- **Mirror/wall projection/clip edges:** C stages indexed ceiling in EBX,
  materializes ESP at 0x477c0, swaps ESI/EDI moves or emits MOVSX EAX,BX instead
  of CWDE. Target direct operands and inherited pointer/word lifetimes.
  `work/clip-complete-next/`.
- **Slope tile lock/board Y:** C uses DH instead of an immediate store, or
  adds a move before EDI. Recover immediate store and EAX-indexed Y load into EDI.
- [Wall separation](../src/engine/wall_push.c) now matches with both compilers.
  Preserve the mask promotions and the early Q30 helpers. The grouped
  engine also needs `copytilepiece` to share the 16-byte argument cleanup.

## Actors and movement

- **`load_numbered_board_`** matches as one 935-byte 10.5 object. Reuse the
  position record for both motion components and narrow the second masked
  angle to a short. The volatile frame arrays make slot zero's aliasing
  explicit without changing scheduling in the earlier map load. Keep the
  bottom-tested loops and the local count before indexing. The register
  identities emit no instructions. The former slot and tag C objects are
  independent regression tests. See [the loader](../src/fate/numbered_board_loader.c).
- **[Startup actors](../src/fate/initialize_board_actors.c)** match under
  both compilers. Assign every actor number to the same signed short and
  write fields in logical record order. Watcom folds the early subscripts,
  then keeps the slot in AX starting partway through actor 103. Explicitly
  widening the loop variable for the inclusive upper bound preserves the
  signed compare. Using two source paths for direct and indexed stores,
  or copying the scheduled instruction order, disrupted register reuse.
- **`collect_input_`** matches completely under 10.0a in
  [one C function](../src/fate/collect_input.c). Volatile key reads,
  signed mouse masks and separate horizontal, vertical and button assignments
  recover the original ordering. A fresh whole-function 10.5 compile emitted
  3,043 bytes against the 3,097-byte target and differed in 2,835 byte positions.
  Constraining the promoted mask and clamp values recovered the final
  761 bytes from three additional 10.5 builds. Keep the ordered stores to
  the map coordinates. The [input fixture](../tools/check_collect_input.py)
  catches variants which reverse those writes. All five earlier C contexts
  remain in use.
- **Counted effect** — The split motion call hid three pending pushes.
  Watcom 10.5 with `/3r /s /or /oa /bt=dos` reproduces the original
  ESP+4, ESP+12 and ESP+16 operands when all seven arguments are visible
  in one call. Bind the sprite conversion to SI after masking the angle.
  Check the buffer contents as well as the arguments and caller's stack.
- **Actor range and routes** — Earlier range and turning trials changed
  the subtraction register and immediate store. The eight zone-routing
  fragments now compile together. Use one index for the 8-byte point
  and 2-byte sector arrays. Keep actor X and the signed zone limit
  live across the direct-path decision. The board prefix remains separate.
- **Teleport sound/destination:** argument setup moves ECX coordinate reload
  and LE sites; destination widens DI instead of DX and adds a copy at +0x7f.
  Recover cross-call lifetimes. `work/terminal-native-next/prep.c`.
- **Sequence coordinates:** /3r /s /or adds EBP/ECX copies before stores.
  Preserve incoming values and sector load under pending movement arguments.
- **Sprite path movement/waypoint:** old whole models regress now-matched frame
  stores/copies despite similar size. Recover remaining visibility/temp lifetimes
  while retaining the 32-byte waypoint frame
  and all eight slots. `work/path-movement-frame-next/`,
  `work/path-target-next/evidence.json`; do not requalify old sptarg23 by size alone.
- **Path-motion `INC EBP` at 0x19b29:** Watcom rejects EBP as a modified C pragma
  register (E1122); retry only if the compiler frame pointer can be freed.
- **Board environment frame:** owner needs 0x2c and player ESP+0x24; private has
  0x28/+0x20. Wide cursor does not grow it; shade home grows to 0x30 without
  moving player. Recover the missing slot and ordered reads.
  `work/board-env-frame-next/REPORT.md`.
- **Board pulse/teleport/panning:** pulse needs carried EAX/EDX/EBX; teleport
  uses BX instead of AX and folds signed tag compare; panning adds ECX save and
  uses whole EBX before the original late BL copy. Recover cursor/carry roles.
  `work/board-teleport-context-next/REPORT.md`, `work/board-panning-context-next/REPORT.md`.
- **Board moving/hinge/late motion:** private EBP saves bias fields and alter
  branches, limits and Y. Recover outgoing rotation arguments, signed low-word
  bound and callback reload order, retaining sound RET8/rotation RET12.
  `work/board-moving-context-next/REPORT.md`, `work/board-hinge-context-next/REPORT.md`,
  `work/board-late-motion-next/REPORT.md`.
- **Activation/vertical damping:** raw ESI return drops ESI save, shifts event
  ESP+0x14 to +0x10 and uses EDI for X. Damping uses SETG/SETL, and compound
  subtraction saves EBX/clobbers live EAX. Preserve actual save/home, ordered
  pushes and sign result. `work/player-activation-flow-next/REPORT.md`,
  `work/player-vertical-damping-store-next/REPORT.md`.
- **Actor profile two:** mode-two private frame 64/caller cleanup differs from
  frame 48/RET12. Inherited ESP+0x20 is read before write; recover real sector seed,
  including overlapping sectors. `work/actor-profile-two-mode-two-next/attempt-3/`.
- **Moving-sprite physics:** frame 0x2c vs 0x30 and EDI vs EAX/AX list index/home;
  volatile union gives frame 0x28/ESI home. Dword reflection loses wide product.
  Recover complete frame/index width. `work/moving-sprite-physics-next/REPORT.md`.
- **Start sequence movement arguments** at 0x12332 retain six NASM bytes. The
  1,017-byte Watcom object has the correct entry, branches, all 50 DATA sites
  and all 14 calls. With `/4r /s /or` WCC386 10.5 copies EBP to EAX before
  loading EDX from `[ESP+12]`. The original loads EDX first. Disabling
  scheduling changes stack offsets and push order. The same order persisted
  with register parameter permutations and the 10.0a probe. Compare the
  pressure on EDX across the spawn, rolls and movement call as a unit.
  Keep both pushes, the Z store, and the callee's twelve-byte cleanup.
- **Actor profile one walk branch** (`0x15711..0x157bd`, 172 bytes): the
  current C slice uses ESI for the base and EBP for the frame while the target
  keeps the base in EDX and frame in ESI. Two private 10.5 variants added
  `in_edx`/cross-register hints, grew the public from 2,546 to 2,581/2,586
  bytes, and invalidated all 25 current slice extents (1,947 placed bytes).
  They recovered no complete new branch span. Keep the existing C/assembly split
  unless a source form preserves the public extent and prior placements. Evidence:
  `work/actor-walk-candidates/sweep.json`.
- The [mouse-held sprite update](../src/fate/mouse_held_sprite.c) now keeps
  the index in EAX during the DX mask. Compiling two alternate projection
  expressions supplies both missing straight-line ranges. Check the live
  registers and stack arguments before moving either join. The earlier
  [C probes](../experiments/held-sprite/) remain available for comparison.

## Menus and gameplay rendering

- **Menu loop entry (`run_menu_loop`)** — A volatile two-field frame
  reordered the count store. A volatile local swapped the stack slots.
  Using the count argument directly, initializing the previous selection
  to unsigned minus one and keeping the returned key live in EAX through
  the comparison reproduces all 283 bytes with both compilers.
- **Glyph and main guard** — Watch for spilled font indices and a merged
  false-path two-byte jump. Keep argument lifetimes and branch width.
- **Menu entries** — A whole-loop candidate now reproduces the 24-byte frame,
  all 48 DATA references and the order of 17 calls. It still takes 1,545 bytes
  for a 1,532-byte target. Index the row array directly and share a caption
  slot between the centered and toggle paths. Preserve both height reads across
  the pause check. The final transfer shares the small-text return. Test the
  complete renderer group before splitting another partial placement.
  A bounded 10.5 sweep with the current source measured the direct-index form
  at 1,417 bytes and the post-`strlen` reload elision at 1,374; the latter adds
  a DATA fixup (46 vs 45) and neither matches a retained ASM span. Keep current
  exact placements until a variant preserves the group layout and relocation
  inventory. `work/menu-entry-candidates/sweep.json`.
- **Mouse menu** — Narrowing the clobber list moves the XOR earlier. Formatting
  cleans up the pushes before the row load. Preserve that argument lifetime.
  `work/dsh-r2-mouse/v3.json`.
- **Save preview:** closest model keeps frame/listener but reorders camera,
  horizon and packed overlay pushes; equal-size alternative fails LE.
  Recover call lifetimes separately from wide arithmetic.
- **Split-screen/view routing:** extra saves bias frame by 12; calls reorder
  volatile Z/horizon. [cx] adds a third argument vs real [ecx]/RET8. Selection
  changes near JE to short JNE and spills score; preserve inherited F+0x40 on
  all-INT-MIN paths and carried winner. `work/render-gameplay-view-angle-next/`,
  `work/render-gameplay-selection-next/REPORT.md`.
- **Renderer middle/world:** map scale loses ESI player/EBP zoom and uses three
  divides. World biases inherited frame, caches handle in EAX and masks counts.
  Recover wide scale/owner roles before clip transfers and pre-draw loops;
  retain original reads and 200-by-320 orientation.
  `work/render-gameplay-middle-next/REPORT.md`,
  `work/render-gameplay-world-corrected-next/attempt-1/placement.json`.
- **Timed message:** width in EDI shifts JBE two bytes; returning BP does not
  recover EBP offset/ESI width and adds copies. Keep callback rereads/signed
  deadline. `work/render-gameplay-timed-offset-next/`.
- **Weapon overlay:** private EDI save/X home keeps Y in EDI and defers pushes.
  Recover EAX Y and enabled branch with ordered signed reads/RET8.
  `work/render-weapon-staging-next/attempt-2/`.

## Video setup

The earlier scanline and page slices are now part of the complete
[display initializer](../src/engine/initialize_video_scanline.c).
The historical engine source supplied the signature check and mode paths.
The pitch stays in ESI through the scanline loop. Both exit paths transfer
to the shared register restore through an external symbol. The resulting
883 bytes match with Watcom 10.0a and 10.5. The
[fixture](../tools/check_initialize_video.py) models BIOS calls and VGA
port traffic and checks the signature success and failure paths.

## Text scrolling

The graphics cell scale calculation matches in C with two explicit CDQ/IDIV
sequences. Ordinary Watcom C division emits a longer sign extension. The three
placed spans verify four LE references and preserve the ESI count scaling.

The following 64-byte bounds calculation now matches in C using the owning
EBP frame. Four explicit word loads preserve the high half of EDX across
products; separate C spans avoid changing register allocation.

The 51-byte clear dispatch also matches from C, including its two direction
paths and the call to the graphics clear routine.

The 69-byte graphics row movement setup also matches, using four inline stack pushes and a verified call to the row mover.

The 93-byte text row movement dispatch matches with six LE references and four inline pushes.

The two text clear paths match another 69 bytes. Two partial AX loads account for 12 inline bytes.

Translated newline handling now matches in C: cursor reset, row comparison, scroll call and row increment.

## Banked graphics mode

The complete C draft passes 76 bounded adapter and mode comparisons. A six-profile
Watcom 10.5 matrix favored the existing size-optimized profile. Equivalent
register-parameter declaration ordering improved the ordered instruction match
and added 41 verified placement bytes. The credited spans include the
probe call, mode setup and publication. The remaining body still differs.
The original compiler version remains unconfirmed.

Six additional 18-byte spans match the repeated buffer-argument setup. Each
span resolves the graphics offset and selector to the original LE targets.

## Generic graphics and runtime compiler trials

A 24-variant Watcom 10.5 graphics-span trial tested narrow pattern arithmetic
and expression ordering. The best instruction similarity was 0.7288 against
the 182-byte target, compared with 0.661 for the existing 171-byte draft.
The score ignores branch destinations and memory addresses and provides no
new exact placement. Existing verified spans remain in use.

Two 18-variant trials of standard string copying and concatenation tested
ordinary C loops and register bindings. Watcom emitted byte tests and
reordered pointer increments where the original uses comparisons and indexed
stores. No complete replacement qualified. A future trial should isolate
those instruction-order differences before changing the accepted owners.

## Integer and binary32 packing

The integer model was tested with Watcom 10.0a and 10.5 under
`/3r`, `/4r` and `/5r`, each with `/s /bt=dos` and one of
`/or`, `/os`, `/ot` and `/od`. The 24 profiles yielded no
additional meaningful contiguous instruction matches beyond the bundled
profile. Eighteen short-exponent C variants also failed to improve the
longest non-branch match. These observations do not identify the original
compiler.

The [binary32 model](../src/runtime/pack_single_model.c) was checked against
100,000 original executions during derivation and 30,360 executions of the
compiled C in the registered fixture. Its remaining assembly handles the
original flag-dependent rounding and packing sequence.

## Concatenation intrinsic and pointer lifetime

The [repeatable probe](../experiments/probe_concat_intrinsics.py) compiles
ordinary scalar and paired-copy loops with the pinned Watcom 10.5 profile.
The `strlen` variants emit 42, 48 and 54 bytes, with an extra saved-register
frame and different scan setup. The scalar variant emits 30 bytes and omits
the segment and string scan operations. None replaces the 47-byte target.
The existing accepted slices remain unchanged. A future attempt needs evidence
for the original register lifetime and segment handling.

Run `python experiments/probe_concat_intrinsics.py REFERENCE` after ensuring
no DOSBox process is running. The probe launches the pinned windowless compiler
and reports matching byte blocks of at least four bytes. Such blocks alone do
not establish a valid instruction or source ownership boundary.

## First text attribute setup

Moving the initial palette setup to register-bound C arguments changed Watcom instruction order around the BIOS interrupt. The tested argument permutations did not reproduce the original sequence. Keep that setup inline until a matching ordering is demonstrated. The loop increments are matched separately.

## Patterned graphics line

A 32-source Watcom 10.5 sweep varied phase comparison, branch ordering and
16-bit rotation expressions in the complete patterned-line draft. It produced
16 distinct CODE outputs, each 191 or 197 bytes against the 176-byte target.
No complete replacement qualified. The next useful experiment should compare
the instruction scheduling around phase calculation and rotation before
expanding the expression matrix. The accepted slices remain in use.

A follow-up with /of produced 180 bytes. Instruction alignment showed a
push/mov frame instead of ENTER and different local offsets. The next test
should isolate local lifetimes and frame layout before changing rotation math.
Positional byte differences alone gave misleading rankings after the frame changed.

## Text-window behavior probe

The [text-window probe](../tools/check_text_window.py) compares the compiled C draft with the original over 192 deterministic cases. It observes drawing and scrolling callbacks, BIOS cursor requests, cursor globals and preserved registers. Callbacks are recorded without executing their implementations. The draft is 308 bytes and the original is 412 bytes, so this does not establish a byte match or change assembly coverage.

## Packed graphics encoding trials

Replacing the high-byte clear in both packed pixel readers with ordinary C
produced the same rendered instructions, but XOR encoded as `30 e4` instead of
the required `32 e4` at offsets 12 and 27. The planar finish count transfer
likewise encoded `mov cl, bl` as `88 d9` instead of `8a cb` at offset 11.
The matching-decomp encoding diagnostic confirms these differences.
Both accepted implementations remain unchanged.

The blit count trial emitted `add ecx, ecx` in place of `shl ecx, 1`.
The two instructions have different flag behavior, so the candidate remains
unqualified. A search of 59 graphics CODE objects against 100 retained
graphics ranges found no relocation-free runs of eight bytes or longer.
The search is diagnostic and excludes non-CODE objects.

## Graphics span scheduling follow-up

Twelve Watcom 10.5 trials varied coordinate evaluation, absolute-value order
and pattern expression grouping. The compiled bodies ranged from 165 to 173
bytes against the 182-byte target. No new unowned instruction run of at least
three bytes matched after binding DATA references and excluding control flow.
The existing 12 verified slices remain unchanged. The next useful experiment
is to isolate the coordinate register lifetimes around the device callback.

## Packet reader and network driver

Watcom emits the original ring length read when the high byte is read first,
the two parts are held in unsigned short locals and the copy index is cleared
before the sum is narrowed to a signed short. Preserve both volatile cursor
reads and the wrap mask. The transmitter uses a long CRC accumulator and the
receiver uses a signed short. A shared expression that narrowed both before
shifting changed the instruction schedule.

The 11 functions from `netinitconnection` through `processreservedmessage`
now occupy one 4,727-byte object. Keeping them in order lets Watcom emit all
15 branches to the shared return without adjustment. The receiver fixture
compares the entire 1,429-byte public and its 80 LE fields. The earlier
four-byte probe in `recvlen.c` is retained only for comparison.
