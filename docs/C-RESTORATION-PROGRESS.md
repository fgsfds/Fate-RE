# Current C restoration status

The [current CODE breakdown](#code-attribution) counts inline assembly
separately and identifies precompiled library contributions.

### Watcom assembly retained in source

[The x87 helper](../src/runtime/ini87386.asm) replaces 39 inline bytes
in a C wrapper that emitted no compiler instructions. Both builds use
the same NASM body. The [fixture](../tools/check_configure_fpu.py)
executes the complete helper, checks the stack and tests two rounding
modes. It models the 287 equality flag and executes the 387 path directly.

[Five CRT members](BINARY-DEPENDENCIES.md#watcom-assembly-evidence)
now have matching historical assembly declarations. This assigns
1,121 bytes to assembly to keep. The 102 compiler instruction bytes
in the stack and fill routines keep their existing C owners.

### DOS startup and x87 detection

The [argument parser](../src/runtime/initialize_arguments.c),
[environment setup](../src/runtime/environment_copy.c) and
[FPU probe](../src/runtime/spawn_fpu_callbacks.c) now compile as three
complete Watcom runtime objects. They incorporate the earlier C fragments
and draw on [Deer-RE at e6ace45a](https://github.com/fgsfds/Deer-RE/tree/e6ace45a595e4212fcb65061ca8557833d06dceb/src/runtime).
The parser and both state callbacks stay private to their objects.

Compiler output grew by **206 bytes** across the three objects. The
argument code gained 117 bytes, environment setup gained 84 and x87
detection gained five. The x87 instructions and the original encodings of
two register operations remain inline. The zero-length register hints in
the parser emit no instructions. The tests cover argument quoting, the
segmented environment copy and x87 callback selection.

### DOS vectors and stream formatting

The [vector reader](../src/runtime/dos_interrupt_vectors.c),
[vector writer](../src/runtime/set_interrupt_vector.c),
[stream formatter](../src/runtime/format_stream.c),
[floating-point fallback](../src/runtime/float_fallback.c) and
[fatal error handler](../src/runtime/fatal_error.c) now build as five
complete objects. The refactoring draws on
[Deer-RE at 66896e14](https://github.com/fgsfds/Deer-RE/tree/66896e14ee563ca918fa1462a6a1b4427944e995/src/runtime).
Both projects trace the vector routines back to Fate's earlier C.

The [formatter audit](../tools/data/watcom-stream-format-transfer.json)
moves 11 inline bytes to compiler output. Passing the diagnostic and status
in the original registers accounts for two more bytes. The five objects
add **13 restored C bytes** in total. They also supply the 36-byte error
message and two function pointers in C. Both callbacks remain private.
The [WLINK trial](../experiments/conventional/README.md#linked-board-updates)
counts all 297 linked CODE bytes independently of the C attribution.

### Software x87 interrupt handlers

[hook387.c](../src/runtime/hook387.c) installs and removes the DOS/4G
or Windows handler. The 202-byte installer and 89-byte remover reproduce
the complete Watcom 10.0a member with eight OMF fields. WCC386 10.5
with `/4r /ms /r /s /or /fpc /zl /zld /nm=hook387 /bt=dos` also
reproduces the two flags, vendor string and 128-byte uninitialized area.
A [later implementation](https://github.com/open-watcom/open-watcom-v2/blob/9b2d603c019abc38fd23e43c9f3d9d3a2c3c52f8/bld/clib/fpu/c/hook387.c#L106)
helped identify the services. The historical member and the demo determine
the instruction sequence and field layout.

The marker audit attributes 231 bytes to the compiler and 60 to inline
assembly, including interrupt calls and control-register access. The two
constant loads and one register clear already supplied 13 compiler bytes.
Replacing the remaining 278 assembly bytes therefore adds **218** restored
C bytes. The original member now serves only as a comparison.

### Emulator startup

The [initialization and shutdown transfers](../src/runtime/emulator_init.c)
now form a separate C module. They share their Watcom names with the
[startup records](../src/runtime/crt_init_records.c) through
[rtinit.h](../src/runtime/rtinit.h). The focused check verifies all eight
registrations, including the final zero byte supplied by the loader.
The [WLINK trial](HISTORICAL-LINKING.md#x87-library-and-fixup-order) tests
the original assembly alignment independently.

### String scanning, radix conversion and video modes

[Substring search](../src/runtime/strstr.c) now uses compiler intrinsics for
the two memory scans, length check and comparison. The 194-byte routine
matches the older Watcom library. Its single-character path retains 22
inline bytes because both tested compilers shorten the first branch by
four bytes. The [tokenizer](../src/runtime/tokenize.c) and
[delimiter map](../src/runtime/delimiter_map.c) reproduce complete Watcom
10.5 library members, including the private cursor and the eight mask
bytes. The build compiles both from source.

[Integer](../src/runtime/itoa.c) and [long](../src/runtime/ltoa.c) conversion
now each form one module with a private 37-byte alphabet and two functions.
The stack reversal and signed wrappers follow
[Deer-RE at b37dde6e](https://github.com/fgsfds/Deer-RE/tree/b37dde6e81191956bc1dbfb5ac9eb1c2f5806364/src/runtime).
Watcom emits the division, lookup and copy loops in C. The 138-byte
and 137-byte CODE segments match 10.0a CLIB3R members 365 and 366.
Their public names identify the earlier pair as `utoa` and `itoa`.
The later pair is `ultoa` and `ltoa`. The restored callers use these
four names without the two additional library aliases. [Tests](../tools/check_radix.py) exercise all four entry
points for bases 2 through 36, signed limits and unsigned wraparound.

The changes move 141 bytes from inline assembly to compiler instructions.
Both digit alphabets remain in the table count. The
[video mode map](../src/runtime/graphics_mode_device_map.c) moves another
138 bytes from assembly to C **DATA**. Its 22 adapter pointers come from
OMF fixups. The sentinel and two alignment bytes complete the 140-byte
object.

### Water animation, playback and teleportation

[Water animation](../src/fate/animate_ripple_texture.c) now compiles as one
855-byte function with Watcom 10.5 and 10.0a. It replaces 81 placements from
12 C objects. All 37 DATA references and both calls to the random number
generator come from the compiler. The eight ripple fixtures check the complete
object, including a [second load address](../tools/check_ripple_control.py),
particle write order, the seven-neighbor stencil and the four output lanes.
These bytes already counted as C.

[Playback](../src/fate/run_recorded_session.c) and input history now share
the [five-byte record](../src/fate/syncin.h). [Sprite teleportation](../src/fate/teleport_sprite.c)
reads the sector from the [engine sprite](../src/engine/bsprite.h).
The [relocated test](../tools/check_teleport_sprite.py) checks the coordinate
copy before the sector change and the visibility bit afterwards.
The [WLINK trial](../experiments/conventional/README.md#linked-board-updates)
keeps 15,761 consecutive bytes from board entry through saving a slot.

### Display setup and engine geometry

[Display setup](../src/engine/setgamemode_display.c) now covers the
initial allocations, palette setup, stereo state and video mode switch
in a single 866-byte Watcom 10.0a object. The 10.5 build uses one
387-byte opening block in place of five pieces. Both builds retain the
previous C logic. The [execution checks](../tools/check_setgamemode_init.py)
include unsupported modes and failures at each allocation step.
The [pixel reader](../src/engine/pixels.c) now uses Watcom's `outpw`
intrinsic for the two bytes formerly emitted by an assembly helper.

[Video messages](../src/engine/video_messages.c) supply 696 initialized
bytes from C. They include the engine signature, VESA identifiers, error
messages and frame rate format. The [renderer](../experiments/conventional/render.c)
also compiles the point drag and previous-wall lookup together, and
uses the common geometry declarations across the room, map and sprite code.

### Startup, shutdown and the main loop

[Startup](../src/fate/initialize_game_subsystems.c) compiles with the tile
preloader. Their 514 bytes lead directly into the 700 bytes of [shutdown,
level selection and the game loop](../src/fate/frame_prefix.c). Watcom
uses the third network argument in BL and preserves EDX across the video
settings call. These declarations replace empty register helpers.
The loop walks the shared [sector and wall structures](../src/engine/bgeom.h).

The [lifecycle fixture](../tools/check_subsystem_lifecycle.py) runs 38
cases at the original addresses and again with CODE and DATA moved. It
checks tile ranges, startup arguments, conditional cleanup, level wrap,
queued input and visits to adjoining sectors. Hardware and subsystem calls
are intercepted. Both Watcom profiles match all five routines and 85 LE
sites in the [menu link](../experiments/conventional/README.md#linked-menus-and-save-slots).

Another 768 initialized bytes now come from C. The [text archive](../src/fate/text_archive_defaults.c)
and [menu defaults](../src/fate/menu_defaults.c) supply 130 bytes and
the [level table](../src/fate/level_defaults.c) supplies 561. The rest
consists of 69 characters including terminators and eight [shutdown
flags](../src/fate/subsystem_state.c). WLINK aligns these objects without
a placement script.

### Timer, driver and sample modules

The [HMI trial](../experiments/conventional/README.md#linked-hmi-drivers-and-timers)
builds 78 functions in 11 translation units. The [driver initializer](../src/runtime/audio_driver_init.c)
now includes shutdown, buffer allocation and the five service callbacks.
The [detector](../src/runtime/audio_detector.c) owns its scan loop. The
[sample controls](../src/runtime/audio_sample_controls.c) share declarations
with the [sample queue](../src/runtime/audio_sample_start.c).

The [timer state](../src/runtime/timer_state.c), [driver state](../src/runtime/audio_driver_state.c)
and compiler string pools replace 10,220 bytes of assembled data. The
timer stack, service callbacks and error messages use symbolic pointers.
The marker audit transfers 18 instruction bytes in driver setup and
shutdown and six in [image loading](../src/runtime/audio_driver_image.c)
to compiler output. [VGA palette output](../src/fate/write_vga_palette.c)
uses a C assignment to the low count word for another four bytes.

The [driver bridge](../src/runtime/audio_dpmi_state.c) and
[mixer globals](../src/runtime/audio_mixer_state.c) supply another 322
initialized bytes. The bridge ends two bytes before the mixer begins.
WASM assembles the [shared mixer service](../src/runtime/mixbody.inc)
with symbolic references to the state and both PCM dispatch tables.
The service remains hand-written assembly. Both compiler versions
preserve all 128 PCM input loops, including the low-word gain accesses.

### Navigation and CD playback

The board initializers and dispatcher use one [packed record](../src/fate/navtypes.h).
Its last two fields are passed to the path selector in floor, ceiling order.
Ten field-specific external names have been replaced by member offsets
on `sprite` and `route_records`. The [native link](../experiments/conventional/README.md#linked-board-paths)
verifies the full dispatcher and all 25 initializers against the demo.

Watcom now emits the two-byte addition of the partial second in
[CD playback](../src/fate/cd_audio.c). The empty register constraints
preserve the two operands and the original order of the packet stores.
The 435-byte object retains its instructions and 23 OMF fields.

### Crusher banks and sector effects

The [crusher unit](../src/fate/crushers.c) compiles 15 consecutive
functions into one 3,270-byte object. Watcom generates 3,190 instruction
bytes and a 60-byte sector tag table. The 20 inline bytes come from
absolute values in initialization, sound distance and shade updates.
Both compilers generate the stack release in `update_level_effects`
when it can jump back to the return in `init_crush_bank`.

The [fixture](../tools/check_crushers.py) exercises all 15 tags and all
15 entry points in the demo, in the restored image and at a second
address. It checks 17 internal calls, the relocated switch, bank guards
and the saved record layout. The [packed records](../src/fate/crush.h)
also supply the sprite flattening code. The [link trial](../experiments/conventional/README.md#linked-board-and-sequence-initializers)
connects crushers to the real animation, interpolation and status functions.

### Movement, mirror preparation and map I/O

The [movement unit](../src/engine/movement_unit.c) contains seven
procedures in their original relative order. It accounts for 10,309
bytes, 235 data references and 43 calls. Visibility and wall pushing
use the return in `copytilepiece`. Line building, height queries and
mirror preparation use the one in `clipmove`. Both Watcom versions
emit all five local jumps. The bundled build regains 15 compiler bytes.
The historical profile still uses separate height and wall push objects
with nine bytes of inline stack cleanup.

The [fixture](../tools/check_movement_unit.py) checks six individual
objects and runs both returns at two new addresses. All 133 height
cases run through the original six-byte restore and check the final
stack pointer and preserved registers. The [collision trial](../experiments/conventional/README.md#linked-movement-and-collision-queries)
also verifies that these calls and hitscan share one sector queue.

The [map reader](../src/fate/load_build_map.c) now uses three Build
`clearbuf` operations. Watcom prepares the first read's width and
destination between the string stores. This returns eight bytes to C.
Compiling the reader and [writer](../src/fate/save_build_map.c) with
the wall scans restores six more bytes of frame cleanup.

### Bitmap text and palette returns

The [256-color text renderer](../src/engine/draw_screen_text.c) draws each
glyph with two nested C loops. Only the three VGA port writes remain inline.
The [combined unit](../src/engine/column_text.c) lets Watcom release the text
and palette frames and use the same `ret 8` in `wallscan`. This replaces
26 inline bytes in the text renderer and three in the palette builder.
The existing wall pair stays adjacent and supplies all 6,219 bytes once.

Both builds use the same [16-color text source](../src/engine/print_text_16.c).
In the grouped 10.5 build Watcom emits 641 of 690 bytes. The remaining
49 belong to 17 port instructions, eight latch reads and eight writes.
The [measurement](../tools/data/watcom-column-text-transfer.json)
records 65 frame, address and loop bytes recovered in C and 47 bytes
returned to the original hardware helpers. Two port reads were already
inline. The net gain is 18 compiler bytes. The separate 10.0a object
still needs three inline bytes for stack cleanup.

The [fixture](../tools/check_column_text.py) compares all seven functions
against six separate objects and executes the grouped callers at
two addresses. Twelve text cases cover all 159 instructions and check
the port sequence, pixel writes and guards. Another 44 cases exercise all
226 planar text instructions and verify the VGA latches. Forty-five palette cases
check allocation, tinting and remapping at each address. Five load and
seven save scenarios check the two map functions at both addresses.

### Shared video returns

The [video unit](../src/engine/video_unit.c) supplies 12,664 bytes across
18 complete functions. Watcom 10.5 needs the ceiling and column functions
first to share their returns. The [10.0a renderer](../experiments/conventional/render.c)
emits them with the original relative order. Both use the same C bodies.

The grouped code replaces the last five-byte standalone VESA jump and
37 inline bytes. Wall ordering gains five register saves and eight exit
bytes. The page selector, presenter, translucent wall scan, art loader,
screen capture, masked wall, polygon filler and view-angle table each
regain a three-byte
frame release. [Marker evidence](../tools/data/watcom-video-unit-transfer.json)
shows no loss of compiler instructions. All 19 former placements still
undergo separate byte and LE checks.

The [verifier](../tools/video_unit.py) checks CODE, public order and the
ordered OMF records, then decodes 17 direct jumps into three register
restores. The exact linker preserves each opcode and condition. When
the publics move apart, only the displacement changes to reach the same
point inside the same function. The [fixture](../tools/check_video_unit.py)
checks all 685 DATA and 113 relative operands against 12 separate objects.
Fourteen former external references now reach the same register restores
locally. Two jumps were already local to the separate objects. The last
one replaces the private VESA return. At two contiguous placements every
local jump must keep the compiler's original bytes.

### Encounter spawning and sequence movement

The last two standalone instruction ranges in Fate gameplay now come from
Watcom objects. Sequence movement gains six compiler bytes. The six bytes
of Build `mulscale7` move from standalone to inline assembly. Both changes
retain all existing compiler instructions. Alignment still has separate
owners.

The [encounter spawn phase](../src/fate/encounter_spawn.c) now uses three
spans for 597 bytes that previously took 35 placements. The main object
has the original 184-byte local frame and two literal tables. Its clock,
trigger checks and initial jump supply 299 bytes. The [first draw](../src/fate/encounter_byte.c)
supplies a nine-byte call and conversion. The main object then supplies
the remaining 289 bytes, including the unmodified branch back to the draw.
All 16 branch displacements match. Watcom 10.0a and 10.5 reproduced the
same complete 1,268-byte caller with 85 OMF records in the trial.

The [fixture](../tools/check_encounter_spawn.py) checks both the placed
and intact prefixes in 78 cases. It checks 91 conversion cases, 189 cases
of the placed signed width and scaled product, and six seeds using the
compiled CRT. The signed width and unsigned repeat enter the historical
`mulscale7` register convention. The result takes bits 7 through 38
of the signed product before truncation to the clip-distance byte.
The [movement proof](#sequence-start-and-movement) covers the second range.

The [menu unit](../src/fate/menus.c) now builds 29 functions in 8,101
bytes with both DOS compilers. Ten presentation functions precede the
row renderer and the 18 menu functions. Combining these sources saves
eight compilations per clean build. Watcom now releases the stack for
the banner, frame and loop, removing nine inline bytes. Both intro
frames use ordinary returns. The cached tile path reaches the marker's
RET with the original six-byte conditional branch.

The [exact build](../tools/bind_menus.py) checks the entire object,
including the renderer context. The six existing renderer passes still
supply its linked instructions. The last 4,745 bytes have three jump
tables, 278 DATA fields, 22 CODE fields and 102 relative references.
The [WLINK trial](../experiments/conventional/README.md#linked-menus-and-save-slots)
independently verifies 12,069 demo bytes and 734 LE sites, excluding
the intervening renderer and its preceding public. The text selection and
configuration modules precede the menu archive. Six more complete objects
follow the keyboard module in demo order. The compiler now supplies the
three single-byte alignment gaps before switch tables.

The [keyboard module](../src/fate/key_bindings.c) compiles six consecutive
functions, an 852-byte string pool and 1,912 bytes of initialized records.
The [fixture](../tools/check_run_key_binding_menu.py) initializes the real
menu records, restores defaults and checks every scan code against all 25
slots. Both compilers preserve the 889 CODE bytes and the shared editable
rows. WLINK resolves 311 pointers in this module and another 65 in the
[main](../src/fate/main_menu_records.c), [configuration](../src/fate/configuration_menu_records.c)
and [control](../src/fate/control_menu_records.c) tables. Together with the
text archive constants, these changes move 1,891 more initialized bytes
from assembly into C. No DATA pointers count toward CODE coverage.

The [text fixture](../tools/check_menu_text.py) checks the direct and
chained returns in 21 banner and intro cases. It also rejects changes to
the unplaced table, row renderer, cached tile branch and shared targets.
The [main menu fixture](../tools/check_main_menu.py) covers 1,442 cases,
including the dispatcher's return through the selection epilogue.

[Video setup](../src/fate/video_setup.c) now compiles its 12 routines,
five switch tables and five alignment bytes in one 2,855-byte object.
[CD control](../src/fate/cd_audio.c) combines the real-mode interrupt,
request packets and playback routines in 2,295 bytes with 20 publics.
The 19 former units retain all their functions across these two objects.
The [setup data](../src/fate/setup_data.c) and CD strings move 1,588 more
initialized bytes from assembly to C. Both Watcom kits place the strings,
video tables and all 15,194 front-end CODE bytes in their original order.
See the [native link results](../experiments/conventional/README.md#linked-presentation-sound-and-settings).

The [configuration reader and writer](../src/fate/configuration.c) now
compile together in 2,836 bytes with 20 public functions. Sharing the
measured register conventions and number conversions reduces empty register
helper declarations from 75 to 57. The [audio controls](../src/fate/audio_settings.c) group
eight accessors in 175 bytes. The [video settings](../src/fate/video_settings.c)
object holds the eight-byte default resolution and both file operations.
These changes save 16 compiler passes and one assembly pass. The default
record counts as compiler-placed data. Both Watcom profiles reproduce
the [same relative layout](../experiments/conventional/README.md#linked-presentation-sound-and-settings).

The [register state handlers](../src/runtime/fpu_register_state.c) supply
reset, FPATAN and FPREM1 as three whole functions. Their 153 bytes include
109 compiler-generated bytes and 44 inline bytes. They replace 12 earlier
placements and 88 bytes of EMU387, adding 52 compiler-generated bytes
after subtracting the earlier work. The [measurement](../tools/data/watcom-fpurstat-transfer.json)
records which earlier ranges each handler absorbed. The reset address
and the jump back to the decoder both refer to the same OMF symbol.

The [D8 arithmetic group](../src/runtime/fpu_d8_register.c) and
[DD register group](../src/runtime/fpu_dd_register.c) each compile to one
contiguous CODE segment. The [extended transfers](../src/runtime/fpu_extended_transfer.c)
use six complete segments to keep the two identical double-pop comparisons
at their own dispatch entries. Together these 19 handlers cover 724 bytes,
including 615 compiler instructions and 109 inline bytes. They absorb 87
previous placements without turning any compiler instructions into assembly.

Five more [secondary tables](../src/runtime/fpu_dispatch_tables.c) contribute
40 symbolic near pointers. The default build now selects 424 fewer bytes from
`EMU387.LIB`. The net gain is 179 compiler instruction bytes, 160 table bytes
and 85 inline bytes. The [transfer checks](../tools/check_x87_transfers.py)
cover all eight stack positions, aliasing, wraparound, separate ES and SS
bases, tag changes, scratch operands and every secondary dispatch slot.
The [arithmetic checks](../tools/check_x87_slots.py) verify the destination
and operand order for both directions of subtraction and division.

The [D9 register group](../src/runtime/fpu_d9_register.c) supplies
15 whole handlers. Watcom's `/zm` switch gives each handler its own
CODE segment, keeping shared tails distinct. The 962 bytes and 64 fixups
match the original placements. Four [dispatch tables](../src/runtime/fpu_dispatch_tables.c)
supply 32 near pointers. The four [indexed jumps](../src/runtime/fpu_register_dispatch.asm)
stay in assembly.

This replaces 510 bytes previously selected from `EMU387.LIB` with 231
compiler instruction bytes, 128 bytes of pointer tables and 151 more
inline bytes. The [marker audit](../tools/data/watcom-d9-transfer.json)
tracks the earlier slices inside their new owners. The [1,152 dispatch cases](../tools/check_x87_d9.py)
check all eight stack positions, tag and status updates, extended constants,
both remainder entries, the arctangent destination, the reset continuation
and the saved input to cosine. The checks stop at math helper
boundaries and resume with modeled results.

The [map editor](../src/engine/editor_group.c) now compiles as one
6,593-byte unit with both Watcom versions. The 3,077-byte map shares
its exit with the line renderer. This retires five fragment sources
and 427 bytes of standalone assembly. Of those bytes, 285 are compiler
instructions and 142 come from Build inline helpers. The exact build
continues to use 916 bytes of C for the planar operations and absolute
values. The [whole-map check](../tools/check_editor_map.py) verifies
all 817 instructions, 51 DATA fields, 18 calls and the shared exit.

The [whole slope renderer](../src/engine/grouscan.c) supplies the complete
294-byte plane selection and tile loading path. It also generates 114
bytes of [control flow](../tools/data/watcom-slope-flow-transfer.json)
at 34 original offsets. The [fixture](../tools/check_slope_flow.py)
compares the entire 3,295-byte routine and all 249 DATA fields against
the linked image. The renderer now has 2,954 compiler instruction bytes,
282 standalone assembly bytes and 59 inline bytes.

The x87 memory handlers now share the [emulator frame](../src/runtime/emuframe.h).
C computes both temporary addresses in 32 arithmetic and comparison
handlers, plus the left stack address in 24 of them. That accounts for
288 bytes previously emitted by inline assembly. Segment overrides,
the remaining register-specific addresses and the indirect dispatch
still use inline assembly. [640 cases](../tools/check_x87_memory.py) check
the helper arguments and exits at every stack position, including both
floating-point loads. The tests stop at helper boundaries.

Another 27 x87 register and store handlers now take a byte offset for the
selected stack slot. Watcom generates 128 more bytes of address arithmetic.
Reserving EAX during the three overlapping saves in each non-popping
integer store keeps the address calculation after the save. The rounding
mask stays in assembly because the tested C forms split the 16-bit AND
into two byte operations. [2,112 cases](../tools/check_x87_slots.py) check
register pairs, sign and control changes, loads, rounding modes, signed
overflow and restoration of the saved 80-bit values.

Five x87 load handlers now [reserve a stack slot](../src/runtime/emupush.h)
in C. The code reads the previous slot, merges TOP into the status word
and clears just that slot's tag bits. Watcom 10.5 with `/3r /s /or /bt=dos`
emits the original `MOVZX` where `/4r` emits a word load and a mask. All
four objects retain the same CODE and fixups. This recovers 145 bytes.
The segment prefixes and the 16-bit AND that clears TOP stay inline.
The tests exercise all eight positions with four different initial status
and tag patterns, including wraparound from slot zero to slot seven.

C now supplies 304 more bytes in 57 handlers across 19 x87 objects. The
[shared operand helpers](../src/runtime/emuframe.h) keep the ES override
on memory reads and writes. Binding a signed word to AX preserves the
separate load and sign extension. C computes the result addresses in EBX
and both arguments of four register comparisons. Those four objects
now contain no inline assembly.

All 19 objects kept their full CODE and fixups. Independent measurements
agree on the offsets of all 459 remaining inline bytes, including 83
single-byte segment overrides. The [marker tests](../tools/tests/test_watcom_marker_retry.py)
cover labels at the end of an inline block and a final jump through the
emulator frame. They reject altered displacements and branches entering
a split instruction.

Five arithmetic modules now compile with `/3r /s /bt=dos`. Removing
`/or` let WCC386 emit one indexed LEA for each operand, including EDX.
The [register handlers](../src/runtime/fpu_register_handlers.c) take both
decoder offsets as arguments. The six register operations and eight
reversed memory operations gain 56 more compiler-generated bytes.
The shared frame header no longer needs either assembly address helper.
All 19 consumers retain the same CODE, publics and ordered fixups. For
the 14 unchanged source files the ordinary and marker objects differ
only in checked dependency timestamps and their checksums.

Six arithmetic handlers that pop the register stack now build as two
complete objects. [Addition and multiplication](../src/runtime/fpu_add_mul_pop.c)
occupy 150 consecutive bytes before the double comparison dispatch.
[Subtraction and division](../src/runtime/fpu_sub_div_pop.c) occupy the
next 300 after that comparison. Their exported names match six existing
dispatch references. WCC386 emits 24 absolute CODE references and six
relative calls. The [slot and tag arrays](../src/runtime/fpu_constant_tables.c)
and the [fraction masks](../src/runtime/fpu_fraction_masks.c) are independent
172-byte and 128-byte CODE objects. The references use the exported
arrays and compiler-generated field offsets. The two arithmetic objects
replace 54 C slices and 24 standalone
assembly fragments without changing any of the earlier 270 compiler
bytes. The [remaining assembly](../src/runtime/fpu_register_pop.asm)
uses two sections with no placeholder bytes.

The default build previously took these 144 standalone assembly bytes
from `EMU387.LIB`. That step reduced the selected library code from 6,043 to 5,899
bytes. Both neighboring dispatch tables remain intact. Of the 144 bytes,
72 are now generated by the compiler and 72 are inline. The [register checks](../tools/check_x87_slots.py)
exercise all 384 combinations of six operations and eight slots per
operand, including reverse operand order and wraparound. The complete
executable still uses the exact builder to place the objects and resolve
the dispatch table.

Watcom's `inp`, `outp` and `outpw` intrinsics now generate 275 bytes
previously supplied by inline assembly in six video units. These are
platform-specific C intrinsics. The machine still executes the same port
instructions. [Mode X](../src/engine/setxmode.c) alone accounts for
199 bytes across 107 writes. Its 13 byte reads stay inline because
`inp` clears EAX before reading AL. A [register probe](../tools/check_graphics_vga_register_probe.py)
checks all 16 adapter IDs with six combinations of register behavior.
[Planar drawing](../tools/check_graphics_planar_drawing.py) checks
the four drawing actions through both pairs of shared controller entries.

The same port intrinsics now generate another 101 bytes across 11 entries
in the stereo, display clearing, EGA text, page flip and editor routines.
The complete 10.0a page module loses the same 15 inline bytes as its split
counterpart. The 10.0a build uses a separate EGA text module and gains
66 bytes overall. The [editor and stereo fixture](../tools/check_editor_video.py)
checks 60 cases against both the reference and the linked object code.
It covers 350- and 480-line mode changes, repeated requests, register
traces, timing arguments and banked copies across the 64 KiB boundary.

[Palette upload](../src/runtime/upload_bios_palette.c) now packs RGB
triples through a far pointer. The compiler generates all three component
stores and adds the buffer offset without an explicit stack address.
Including the DPMI flag setup, 50 instruction bytes moved to C.
[Ten upload tests](../tools/check_palette_upload.py) check both interrupt
adapters, selectors, allocation failure and the bounds of a full palette.

All 64 [PCM resamplers](../src/runtime/audio_input_pcm.c) now advance the
fractional cursor in C. The 48 multibyte variants also select their byte
stride in C. The mixer still uses the processor carry flag, and Watcom
generates 720 more instruction bytes. The [mixer checks](../tools/check_pcm_mixer.py)
exercise the compiled input object in 896 cases, including the two sides
of the first carry, and reject six mutations. Two clean WMAKE builds gave
identical PCM executables with 692 native LE records.

The [earlier slope entry](../src/engine/grouscan_entry.c) remains a
comparison source. Reusing the whole renderer through the tile load
recovers 92 inline bytes, including the shared frame and four early
exits. A single [330-byte function](../src/engine/grouscan_geometry.c)
updates the tile cache, computes the first wall vector and scales it
using the same frame. Its nine stack accesses recover 36 more bytes.
Two automap sites now each reuse one continuous 66-byte square root.
The [entry](../tools/check_grouscan_entry.py) and
[wall](../tools/check_grouscan_geometry.py) tests cover both addresses.

[Palette reads and writes](../src/runtime/replace_graphics_palette.c) now
use C to split RGB channels, pack DAC requests and build the EGA color
and index. Watcom generates another 81 instruction bytes. The
[48 palette checks](../tools/check_palette_bios.py) cover register
preservation, DAC replies, legacy color searches and unsupported adapters.
BIOS calls, three 16-bit shifts and the original byte-register operations
remain inline.

[Hercules setup and text clearing](../src/runtime/set_standard_text_rows.c)
now use C for the controller arguments, BIOS fields, text page address
and blank character. Watcom generates another 68 and 41 bytes respectively.
The [display checks](../tools/check_bios_display.py) verify both text
buffers, empty rectangles, all 15 Hercules port writes and the bounds
of the 32 KiB clear. The hardware I/O and repeated stores remain inline.

Three [display routines](../src/runtime/set_standard_text_rows.c) now use C
for BIOS request arguments, mode preservation and adapter selection.
Watcom generates 77 more instruction bytes. The [display checks](../tools/check_bios_display.py)
exercise 22 BIOS response sequences, including a rejected mode, both legacy
fallbacks and an EGA probe that clears only CL. They verify the equipment
byte through a separate BIOS selector and check that BP survives each call.

The PCM input and output modules now each start with a 256-slot C table.
Their 160 function pointers use the symbols of the routines that follow.
The other 352 entries are zero. The [table check](../tools/check_pcm_dispatch.py)
checks every slot and rejects 16 changes to the OMF fields and reserved
entries. These tables move 2,048 bytes from assembly data to compiler data.
The instruction and inline counts are unchanged. The
[WMAKE PCM target](../experiments/conventional/README.md#linked-pcm-mixer)
links both complete objects without the demo or a placement inventory.

All 32 [PCM output loops](../src/runtime/audio_output_pcm.c) use C for
input advancement and for advancing word and stereo destinations. Removing
`/or` from this module keeps each increment after the last load or store
that uses the old pointer. The 1,384-byte loop body has 168 fewer inline bytes.
The [output fixture](../tools/check_pcm_output.py) checks 128 combinations
of signed limits, wraparound, clipping and channel order. It also checks
cursor positions and access widths, including the single word store for a
pair of 8-bit channels. Four deliberate errors fail the checks.

The [PCM input mixer](../src/runtime/audio_input_pcm.c) now compiles as
128 complete functions occupying 6,976 bytes after its table. It replaces 190 placements
from two objects, including 37 separately compiled byte loads. Each 8-bit
reader keeps the incoming low byte and replaces the high byte. Watcom
10.5 with `/3r /s /bt=dos` emits all 96 zero extensions before the gain
multiplications and 13 more signed conversions after them. This moves
327 bytes from inline assembly to C. The mixer retains 2,656 inline bytes.

The [object check](../tools/pcm_byte_layout.py) pins the public order,
unbound CODE and all 608 ordered symbolic fixups, including the 128 table entries. The [byte checks](../tools/check_pcm_byte_sections.py)
exercise all 96 high-byte loads with distinct incoming registers and a
guarded source buffer. The [loop checks](../tools/check_pcm_mixer.py)
run five cases per function and verify gains, channel order, fractional
carry, memory accesses and cursor positions. The two suites reject eight
deliberate errors.

The [geometry queries](../src/engine/hitscan.c) now share a translation
unit. Both compilers generate the register saves, stack cleanup and
shared return jumps for the 271-byte segment and 246-byte ray tests.
These two functions now use 56 inline bytes for fixed-point arithmetic,
down from 100. Their 44 new compiler bytes leave earlier C work intact.

Watcom 10.0a reproduces all 6,413 bytes of the four functions together.
Watcom 10.5 matches the final 2,145 bytes directly. The default build
retains the existing hitscan placements to preserve the C implementations
of several arithmetic helpers. The [intersection checks](../tools/check_intersections.py)
reject a one-byte displacement error in either jump to the shared return.

The [startup group](../src/fate/main.c) now calls ten restored functions
by their exported names. The [board loader](../src/fate/board_loader.c)
also calls `initialize_board_entry` directly in all five compilation
contexts. Both paths preserve the original bytes and LE pointer sites.

The [startup fixture](../tools/check_startup_group.py) checks default
and custom board selection, load failures, linked player lists and the
501 record updates. It runs twelve scenarios on the demo and compiled
code with external callees stubbed. Three negative controls check error
handling, the last record and the completion flag.

The [counted player effect](../src/fate/spawn_counted_player_effect.c)
now supplies all 374 bytes from C under Watcom 10.5. A single seven-argument
motion call lets the compiler track the position buffer across three
pushes. The two stores and the reload now cost zero inline bytes. This
form depends on Watcom's argument order and register bindings.

The [fixture](../tools/check_counted_player_effect.py) checks seven
scenarios on the original and restored routines. It verifies the reused
position buffer, the sprite ID with nonzero upper bits on return from
the spawner, all 27 LE sites and the exit stack. Three incorrect slot
displacements and a missing sign extension are rejected.

The [actor route](../src/fate/route_sectors.c) now compiles as one
1,786-byte function with a 100-byte switch table under Watcom 10.5.
Both profiles use it. Its named 44-byte frame lives across the board
dispatch, waypoint scan, signed sector tests and target selection.
The compiler emits the final seven-byte return. The [binder](../tools/bind_sprite_routes.py)
checks all 150 DATA fields, 26 CODE fields and 34 calls.

The [routing tests](../tools/check_route_sectors.py) run 18 isolated
cases and 11 full calls each on the original, matching and typed
implementations. They cover both signs of the 255/256 boundary on each
axis, floor changes and nonzero point indices. Three mutations test
signedness and array strides. The [dispatch tests](../tools/check_sprite_route_dispatch.py)
also cover all 25 board slots, six cache cases and six OMF mutations.

The [status panel](../src/fate/status_panel.c) and
[gameplay update](../src/fate/gameplay_update.c) each compile as a
complete public with Watcom 10.0a and 10.5. Assigning `panel_top` before
the first tile call restores the original instruction schedule. A
zero-byte constraint on the sector column keeps the row offset in EBP.
Together these two objects supply 1,937 C bytes, 154 data references
and 33 calls. They replace eleven placed fragments, including the last
separately supplied public entry. The two superseded helper sources
and controller placement file are retired. No restored bytes move to
assembly or gain duplicate credit.

The [panel fixture](../tools/check_status_panel.py) runs 40 cases and
the [gameplay fixture](../tools/check_gameplay_update.py) runs 32 cases
plus 128 register checks on the actual sector lookup. Both also reject
mutations in the complete objects.

[Mouse scaling](../src/fate/mouse_scale.c) uses one compound assignment
per axis. Watcom 10.0a and 10.5 generate all 61 bytes, including the
eight x87 bytes previously supplied inline. The [test](../tools/check_mouse_scale.py)
runs the real conversion helper under four rounding modes and checks
signed products, aliased coordinates and x87 stack balance. The
[input link](BINARY-DEPENDENCIES.md#mouse-scaling-and-runtime-demand)
still selects the same runtime providers.

The [menu loop](../src/fate/run_menu_loop.c) now supplies its entire
283-byte body. Both Watcom compilers generate the 17-byte entry,
the two-byte enabled-row shift and the three-byte stack release
before the shared return. The [menu test](../tools/check_run_menu_loop.py)
checks 19 LE fields and covers all 32 mask bits, demo backgrounds,
previews and cancellation at the original and independent placements.

[Video shutdown](../src/engine/shutdown_video_engine.c) now compiles
all 236 bytes, including 65 previously written inline. Watcom 10.0a
and 10.5 produce the same register saves, `outp` writes and release
loop. The [test](../tools/check_video_shutdown.py) checks repeated
shutdown, sparse and full palette banks, the shared return and 14
LE fields at the original placement. It also runs the object elsewhere.

[Presentation input](../src/fate/presentation_input.c) now calls the
[Build mouse reader](../src/engine/getmousevalues.c) by its public name.
The 90-byte object places initialization first, matching the binary's
order. The [input test](../tools/check_presentation_input.py) exercises
keyboard priority, ignored scan code 170, signed movement, held buttons
and a missing driver at two placements. The 27 inline bytes still issue
the mouse interrupts and transfer their results.

The [palette fade unit](../src/fate/palette_fade.c) combines 15 functions
from four objects. Both Watcom 10.0a and 10.5 reproduce the 1,605 bytes
with 91 absolute fields and 17 relative references. The scaler now declares
that it preserves EDX. In the combined unit the compiler shares the table
builder's six-register return with the updater, eliminating the external
return label.

[The combined test](../tools/check_palette_pipeline.py) follows each timer
through table selection and the actual DAC loop. The entry at raw
`0x5bce4` drives green and the one at `0x5bceb` drives blue. Correcting the
two provisional names leaves both addresses and all code bytes unchanged.

The [VGA wait](../src/fate/wait_vertical_retrace.c) and
[DAC upload](../src/fate/write_vga_palette.c) share one 50-byte object and
[register declarations](../src/fate/vgapal.h) with the fade caller.
The wait consumes ECX and clears DF. The upload then sets only CX before
streaming 256 RGB triples. Watcom generates the port setup and DAC index
write. The two named assembly loops account for 13 bytes each.
[Simulated I/O](../tools/check_vga_palette.py) checks the polling sequence,
registers, 768 reads and 769 writes for each pair.

The [ripple initializer](../src/fate/initialize_ripple_tables.c) keeps the
radius byte offset separate from the sample number so Watcom emits both
indexed stores. Only the six bytes of Build's `klabs` remain inline.
Together these changes recover 24 more compiler-generated bytes.

The [key](../src/fate/run_key_binding_menu.c) and
[mouse](../src/fate/run_mouse_button_menu.c) menus share the
[packed binding fields](../src/fate/bindmenu.h) with key validation.
Watcom generates all 1,008 menu bytes, including the row formatting calls
and their stack cleanup. Store each scan code before advancing the row.
Moving the increment earlier shortened the keyboard loop by two bytes.

[Sprite activation](../src/fate/proximity_sprites.c) now uses
`/3r /s /or /bt=dos`. This profile reproduces the byte compare and store
while letting Watcom save EBP and use it for both sight coordinates.
[Playback](../src/fate/run_recorded_session.c) retains six inline bytes
for the EBP save, reset and restore and the BIOS interrupt. These four
functions gain 87 compiler-generated bytes and retain all 144 LE fields.

[Wall bunch rendering](../src/engine/wall_bunch.c) replaces 746 placements
with one object and gains 649 compiler-generated bytes. All 7,192 bytes
previously matched by the 18 C fragments remain in C. Both compilers
retain the two stores that roll back a hidden portal. A separate
[WLINK test](HISTORICAL-LINKING.md#wall-counter-binding) confirmed
their common target.

[Opaque and masked walls](../src/engine/wall_columns.c) now compile as
two complete functions under both Watcom versions. One object replaces 784 sections
from 20 C objects and two standalone assembly inputs. It reproduces 6,219
bytes, 368 DATA references and 45 calls. Of the 702 standalone bytes, C
recovers 626. The remaining 76 bytes implement fixed-point multiplication
and port output. Two original `setgotpic` expansions also account for 88
bytes previously matched in C, for a net reduction of 538 assembly bytes.
The earlier sources remain available. The automap still uses two bytes
from the [clipping test](../src/engine/wallscan_clip.c), and the two sprite
objects retain their other uses. See the
[source evidence](BUILD-SOURCE-REFERENCES.md#wall-scans).

The two [movement and collision functions](../src/engine/clip_lines.c)
now compile in one object on both Watcom versions. It replaces 501
placements in the default build and adds 503 compiler-generated bytes.
The [WMAKE trial](../experiments/conventional/README.md#movement-and-height-queries)
also compiles the height query in the same unit. This recovers its
compiler-generated stack release and shared return.

Both Watcom versions compile the [sector scan](../src/engine/sector_scan.c),
[vertical query](../src/engine/vertical_range.c) and
[tagged object search](../src/engine/hitscan.c) from the same three C
units. This replaces 396 C slices and 227 assembly placements in the
default build. The 6,447 bytes include 172 DATA references and seven
relative transfers.

| Function | Previous C | Current C | Current inline | Net C gain |
| --- | ---: | ---: | ---: | ---: |
| `scansector` | 1,525 | 1,745 | 108 | 220 |
| `getzrange` | 2,531 | 2,858 | 108 | 327 |
| `neartag` | 1,376 | 1,542 | 86 | 166 |
| Total | 5,432 | 6,145 | 302 | 713 |

The original copy and absolute-value helpers now account for 27 bytes
previously generated from C. The earlier sources remain available for
comparison. The [sprite gate object](../src/engine/neartag_sprite_gates.c)
still supplies two guarded slices to hitscan. The complete collision
unit supersedes the five former uses of [face sprite height](../src/engine/getzrange_face_sprite.c).

Both compilers now generate [wall separation](../src/engine/wall_push.c)
as one 999-byte function. It replaces 46 placements and reduces inline
assembly from 398 to 25 bytes. The remaining instructions implement one
Q30 divide, two Q30 products and a three-byte stack release. The bundled
build gains 373 compiler-generated bytes. The optional build already
used the complete routine.

The [collision tests](../tools/check_pushmove.py) exercise all 291
instructions at two addresses. The old setup and frame objects provide
comparison cases only. The [WMAKE experiment](../experiments/conventional/README.md#compiler-generated-shared-returns)
places the tile copy before wall separation so the compiler can generate
the full shared exit, including the stack release.

The [complete polygon filler](../src/engine/fillpolygon.c) covers
2,026 bytes in both builds. One object replaces 152 C slices and
54 assembly sections. Watcom generates 1,981 instruction bytes. Of the
45 inline bytes, 34 implement fixed-point arithmetic, eight select VGA
registers and planes, and three release the stack before a shared return.
The old slices generated eight bytes of division setup and all eight
port writes in C. Counting those 16 bytes as inline gives a net gain of
167 compiler bytes. The five former C files remain available for
comparison. The two unrelated uses of the old span comparison now come
from the [presentation unit](../src/engine/presentation_byte_value.c).

The [whole-function tests](../tools/check_fillpolygon.py) exercise all
576 instructions in 75 scenes at each of two addresses. They check
16.16 edge crossings, multiple loops, empty spans, plane selection,
raster arguments, accumulated translucent area and the full shared
return. The five narrower polygon fixtures still run.

The [16-color text test](../tools/check_draw_ega_text.py) checks both
independent Watcom objects against the same controller model at two
addresses. The [grouped check](../tools/check_column_text.py) also runs
the shared wall return. The [port](../tools/data/watcom-ega-ports-transfer.json)
and [loop](../tools/data/watcom-ega-loop-transfer.json) measurements of
the earlier register-based version remain linked to the current audit.

[Keyboard turning](../src/fate/player_turn.c) covers 200 consecutive
bytes, including all twelve branches and eleven symbolic data references.
Both Watcom 10.5 and 10.0a generate the body with `/4r /s /or /bt=dos`.
One placement replaces 27 earlier C sections and six assembly branches
totalling 16 bytes. The old C sections still serve as comparison cases.

The [turning tests](../tools/check_player_turn.py) run 120 cases in each
of two contexts, the shared player frame and a private Watcom call. All
58 instructions execute. The private call reads the same button word at
ESP+24 after three register saves, returns with `ret 12` and never puts
its saves or cleanup into the game. Tests cover the 17-sample ring,
signed word overflow, division toward zero, angle wrapping and idle
clearing. The idle store uses the history symbol with a signed −2 addend.

The [movement prefix](../src/fate/player_motion.c) now covers input,
deferred movement, forward and sideways motion, collision and mouse look
in four calls. Together with keyboard turning and two short windows from
earlier C, the entire first 1,152 bytes use 18 placements, down from 155.
The new bodies supply 895 bytes, including the last 43 standalone bytes.
All 128 superseded compiler sections remain checked as comparison cases.

The [fixture](../tools/check_player_motion.py) verifies 81 DATA operands
and all 244 instructions in the four complete calls. It compares 146
paths at two private addresses, including deferred clipping, updated
coordinates, negative player status and both horizon buttons pressed.
The [frame description](EXACT-BUILD.md#player-movement) explains why
two windows retain earlier code. All 4,176 bytes of the player update
now come from C units, including the eight inline bytes of `ksgn` below.

[Vertical movement, Z integration and pose](../src/fate/player_vertical_pose.c)
and [wall use and activation](../src/fate/player_activation_motion.c) cover
2,573 consecutive bytes before weapon handling. Watcom 10.5 and 10.0a
both reproduce the two bodies with `/3r /s /or /bt=dos`. They use the same
[packed layouts](../src/fate/plgeom.h).

| Body | CODE | Data references | Calls | Branches |
| --- | ---: | ---: | ---: | ---: |
| Movement through pose | 1,387 | 101 | 12 | 43 |
| Wall use through activation | 1,186 | 83 | 16 | 29 |

Moving the boundary to wall use lets Watcom spill the sector pointer
at ESP+16 during clipping. The player index saved at ESP+12 survives
the sprite callback. The movement function reserves 20 bytes and reads
the input at ESP+24. A separate call to the interaction function has
two coordinate locals and an inherited event at ESP+20. Neither private
prologue nor cleanup enters the game. The original path shares one
frame across these phases. Recovering the surrounding function remains
a prerequisite for a conventional link.

The change replaces 91 previous vertical and Z placements plus the
former combined pose and interaction body. Of 93 standalone assembly
bytes, 85 now come from compiler instructions. The other eight match
the `ksgn` expansion in the historical Build header and `keepaway`
object code. The [helper check](../tools/build_inline_evidence.py)
requires all eight bytes at raw `0x510f8` and a single measured call.
It does not establish which source text the game originally used.

The [complete interaction test](../tools/check_player_interaction.py)
checks the original path and both relocated calls in 440 cases.
It compares registers, frame, tables, RNG state and calls at the Z,
pose, use, activation and weapon boundaries. It follows a changed
sector and water sound through damage and healing and rejects five
altered branches. External clipping, sprite updates, status changes
and event dispatch use ABI stubs. The earlier split C implementations
remain independent controls.

[Masked portal drawing](BUILD-SOURCE-REFERENCES.md#masked-portal-drawing)
now uses one 1,335-byte C function in place of 100 C spans and 35
assembly fragments. The compiler generates 1,265 bytes, a net gain of 94.
Of the 70 inline bytes, 23 from the original fill helper and three
from the frame release had separate C implementations. The sprite
renderer still uses the eight C spans for fill counts.

[Visibility and rotation](BUILD-SOURCE-REFERENCES.md#portal-visibility-and-point-rotation)
gain 138 compiler bytes. The two engine functions now use 33 inline
bytes in 628. Three release the visibility frame and the other 30
implement the original fixed-point products. Both shared returns use
symbolic OMF references. The [native WMAKE trial](../experiments/conventional/README.md#compiler-generated-shared-returns)
also generates the rotation return directly.

The [capture unit](BUILD-SOURCE-REFERENCES.md#planar-pixel-reader-and-pcx-capture)
brings the planar reader and PCX encoder together in `scrncap.obj`.
The reader gains 92 compiler bytes. Its five port writes and four video
reads account for the remaining 13 inline bytes. The encoder retains all
1,303 compiler bytes and 16 inline bytes.

The [ART unit](BUILD-SOURCE-REFERENCES.md#art-files-and-tiles)
replaces three objects with one. All 184 compiler bytes in the permanent
allocator remain C. The reader gains 57 C bytes and the scanner gains 102.
Of the 1,321 bytes, only a two-byte string clear and a three-byte stack
adjustment remain inline.

The [palette functions](BUILD-SOURCE-REFERENCES.md#palette-initialization-search-and-brightness)
match 1,286 bytes in two complete C objects. The 478-byte search is
unchanged and now shares an object with its initializer. C replaces 74
inline bytes in initialization and 85 in brightness. The 70 remaining
inline bytes are 64 for aligned memory clears and six for DAC writes.
No former compiler instructions moved to assembly.

The [three slope queries](BUILD-SOURCE-REFERENCES.md#slope-heights)
match 823 bytes. C generates 606 instruction bytes and 217 remain inline,
including the historical square root, fixed-point math and a three-byte
stack adjustment. Recovering the frames and address calculations moved
160 bytes to C. Using complete original helpers moved 64 bytes back to
inline assembly, for a net gain of 96 C bytes. The combined unit retains
both named shared returns and 33 LE pointers.

The [simulation](../src/fate/interpolation.c) and
[drawing](../src/fate/interpolation_draw.c) units contain all five
interpolation functions. Together with the slope queries, the regrouping
reduces five compiler objects to three without changing any of their
1,152 bytes or 63 LE operands. The [interpolation fixture](../tools/check_interpolation.py)
checks registration, duplicate suppression, removal, backup, signed
interpolation and restoration across seven ratios.

At `c2d4b62e` the [marker audit](RECONSTRUCTION.md#inline-assembly-audit) covered
all 12,140 placements in the bundled build. It resolved the last 515
instruction bytes across 39 placements. Of those, 287 were generated by
the compiler and 228 were inline assembly. The change in reported
assembly reflects better measurement. Executable bytes stayed identical.

The five [tile and mirror routines](BUILD-SOURCE-REFERENCES.md#tile-surfaces-and-mirrors)
match under both Watcom compilers. C generates 2,409 of their 2,770 bytes.

| Routine | Bytes | C instructions | Inline | Net C gain |
| --- | ---: | ---: | ---: | ---: |
| Save tile view | 377 | 347 | 30 | 101 |
| Restore view | 309 | 279 | 30 | 36 |
| Transpose square tile | 180 | 156 | 24 | 79 |
| Prepare mirror | 712 | 573 | 139 | 46 |
| Complete mirror | 1,192 | 1,054 | 138 | 50 |

Compiler output replaced 416 inline bytes. Restoring the original swap,
fill and reverse-copy helpers reclassified 104 bytes as inline assembly,
for a net reduction of 312. The previous 42-byte tile mode save remains
in the complete function. Its [separate C implementation](../src/engine/tile_view_modes.c)
now serves as a test oracle and contributes no executable bytes.

The [mode test](../tools/check_tile_view_modes.py) compares both C
implementations with the original in 144 cases. The [transpose test](../tools/check_square_tile_rotation.py)
checks which pixels are written, including the untouched diagonal and
non-square inputs. The two view and two mirror tests cover 52 more cases.

The [weapon input section](../src/fate/player_weapon_tail.c) now covers
all 441 bytes from 0x2c27a through 0x2c432 in one placement. This retains
379 previously recovered bytes and replaces 62 assembly bytes. Watcom
10.5 emits the memory increment and reread of the mode byte directly.
The test-only return at the end of the compiler object is excluded.
The enclosing player routine still supplies the frame and its cleanup.

The [weapon fixture](../tools/check_player_weapon.py) runs 95 cases on
the original section, the placed code and the isolated compiler output.
The verifier checks 23 local branches, 40 LE sites and both inventory
calls. The [save and load menus](../src/fate/save_menus.c) generate all 825 bytes
without inline instructions. Their 15 scenarios include a valid file
descriptor of zero and the final slot. The save menu passes the signed
low word to preview rendering before it checks the full cursor value.

Five complete Build functions now generate 1,686 of 1,779 bytes from C.
Both Watcom compilers reproduce them with the normal register profile.

| Function | Bytes | Generated instructions | Inline | Net inline reduction |
| --- | ---: | ---: | ---: | ---: |
| [Neighbor height](../src/engine/neighbor_height.c) | 208 | 208 | 0 | 110 |
| [Palette remapping](../src/engine/makepalookup.c) | 462 | 431 | 31 | 176 |
| [Nearest color](../src/engine/initialize_color_lookup.c) | 478 | 478 | 0 | 120 |
| [Viewport](../src/engine/setview.c) | 384 | 370 | 14 | 35 |
| [Aspect and horizon](../src/engine/setview.c) | 247 | 199 | 48 | 26 |

The compiler took over 469 bytes. The historical `divscale32` helper
now supplies the two-byte zeroing instruction at 0x56f74, previously
generated by passing zero to a narrower division helper. Assembly fell
by 467 bytes net. The [neighbor tests](../tools/check_neighbor_height.py)
check wall order, strict comparisons and signed limits. The
[palette tests](../tools/check_plain_palookup.py) compare each color
query against a fixed-point calculation, including darkening channels.

Three complete functions now generate 442 more bytes from C in both
builds. Both Watcom compilers match the same source with `/4r /s /or /bt=dos`.

| Function | Bytes | Generated instructions | Remaining inline | Recovered from inline |
| --- | ---: | ---: | ---: | ---: |
| [Crusher update](../src/fate/crushers.c) | 487 | 481 | 6 | 41 |
| [Horizontal spans](../src/engine/hline.c) | 565 | 498 | 67 | 199 |
| [Translucent walls](../src/engine/transmaskwallscan.c) | 440 | 427 | 13 | 202 |

The crusher update uses typed bank, sector and entry records in two loops.
A signed comparison preserves the shade limit. The first loop checks
collisions and finishes sounds before the second loop restarts queued
crushers. Only the six-byte absolute value remains inline. The [crusher checks](../tools/check_update_level_effects.py)
exercise 14 cases including both signs at the shade threshold and both
invalid bank boundaries.

The [room renderer](../src/engine/drawrooms.c) compiles as a single
1,088-byte function on both Watcom versions. It replaces 59 C fragments
and 39 assembly ranges. The compiler generates 1,008 bytes and Build
helpers supply 80 inline bytes. Assembly fell by 137 bytes overall.
The VGA port write at `0x4499f` moved from the Watcom intrinsic to the
one-byte Build helper. The former [viewport](../src/engine/drawrooms_view.c),
[scan](../src/engine/drawrooms_scan.c) and [assembly](../src/engine/drawrooms.asm)
sources remain available for comparison outside the build.

The [scan fixture](../tools/check_drawrooms_scan.py) verifies all 121 OMF
references. Three whole-function cases cover both exits and a complete
draw iteration, including the shared register restore and stack cleanup.

[Wall column preparation](../src/engine/prepwall.c) now compiles as one
919-byte function in both Watcom versions. The compiler generates 813
instruction bytes, including the shared return branches and 226 bytes
previously written in assembly. The 15 fixed-point operations retain
106 inline bytes. The [projection fixture](../tools/check_prepwall.py)
checks both exits, 51 data references and 14 cases covering interpolation,
clamps, zero repeats, signed division and horizontal flips.

The [palette table builder](../src/fate/palette_fade_tables.c) generates
all 649 bytes with both Watcom compilers. A 20-byte local frame, three
nested loop pairs and empty register constraints replace the remaining
61 inline bytes. The six-register return at `0x36587` is also used by
the [fade updater](../src/fate/update_palette_fade.c). The
[table fixture](../tools/check_palette_fade_tables.py) independently
computes all 9,216 output bytes for five palettes, checks adjacent memory
and verifies the caller's stack and preserved registers.

The [near-heap allocator](../src/runtime/near_malloc.c) replaced 18 C fragments
and 14 assembly ranges. The first whole object matched with Watcom 10.5
and 10.0a. A [near-pointer selector](EXACT-BUILD.md#near-heap-and-memory-fill)
now lets WCC386 10.5 generate all 227 bytes, including the read of DS.
The [allocator fixture](../tools/check_near_malloc.py) covers all 84
instructions at two addresses in 150 cases, including overflow, search
restarts, allocation failures, growth retries and segment restoration.

The unbound CODE matches the Watcom 10.0a `nmalloc` archive member
at offset 136032 in the pinned DOS `CLIB3R.LIB`. All nine data references
and three relative calls agree after mapping the external names.
Both CODE segments have SHA-256
`59021df45a39d61bf83b6c3f95b15b684211b7b6eba09678421c439c5bc18ff8`.
The reconstructed public and heap globals still have project-specific names.

The [save-slot preview](../src/fate/save_slot_preview.c) now builds as
one 579-byte function with both Watcom versions. Its 543 compiler bytes
include all 501 bytes from the previous 23 C fragments. Six original
fixed-point multiplies occupy 36 inline bytes. Watcom releases both
locals before the jump to the shared menu return.
The [preview fixture](../tools/check_save_slot_preview.py) verifies the
five calls, 51 LE references and shared return at two addresses. It
exercises all 127 instructions, including angle wrap and negative scale.

The [weapon overlay](../src/fate/draw_weapon_overlay.c) now compiles
all 169 bytes without inline assembly. The compiler computes both 16.16
coordinates and emits the call to `rotatesprite_`. The call preserves
the full tile slot and sign-extends the shade. An empty register constraint
keeps the X origin live during shade setup. The [overlay test](../tools/check_draw_weapon_overlay.py)
checks all 11 LE references, the call and all 51 instructions at two
addresses, including negative sine values and 32-bit wraparound.

Both compilers build [the tagged object search](../src/engine/hitscan.c)
as a single 1,628-byte function. Marker objects attribute 1,542 bytes to
the compiler and 86 to Build arithmetic helpers. The previous five units
generated 16 bytes of tests and negations that now belong to four
original absolute-value helpers.

The [32 search cases](../tools/check_neartag.py) execute all 463
instructions with the linked intersection routine. They check which tags
survive a nearer sprite, how often a portal is scanned and how truncation
affects the distance when a second wall shortens the ray.

The [map writer](../src/fate/save_build_map.c) now generates 375 of
378 bytes directly from C. Both Watcom versions emit the descriptor
conversion, header writes and two status-list loops. The only inline
instruction releases the two local slots before the shared return.
The [map tests](../tools/check_save_build_map.py) exercise all 106
instructions and check 12 LE references, 14 calls and the exit jump
at two placements of the compiled function.

[Network initialization](../src/fate/network_initialize.c),
[shutdown](../src/fate/network_shutdown.c), [IPX](../src/network/ipxctx.c)
and [serial setup](../src/network/serialin.c) now compile together. Both
Watcom versions reproduce all 1,972 bytes, including both jump tables and
a byte of alignment. The resulting object replaces twelve IPX slices and
119 standalone assembly bytes. Watcom generates the register saves, socket
arguments and all four shared exits. Inline assembly falls by 20 bytes
overall. The four hardware interrupts and 19 port instructions initially
remained. Watcom now emits eight of the serial writes via the `outp`
intrinsic. Reading the port first lets the compiler load the full command
into EAX, and the high divisor byte needs the base in EDX. Three writes,
eight reads and the four interrupts still use explicit assembly.

The [network tests](../tools/check_network_init.py) exercise 23 cases
with simulated interrupts and a bounded low-memory buffer. The [UART
tests](../tools/check_serial_init.py) run 38 cases with the shared IPX
return from the object. Together they detect six deliberate mutations.

The [VESA BIOS unit](../src/fate/vesa_bios.c) groups the cleanup callback,
buffer transfer, query and framebuffer mapping in their original 751 bytes.
The [page controls](../src/fate/select_vesa_draw_page.c) group the 64-byte
DAC routine with the 164-byte selector. A four-register function pointer
and a new EBX lifetime after loading the bank shift recover eight inline
bytes. The byte-wide DAC test avoids an extra eight bytes on Watcom 10.0a.
Both units use the [same register and controller types](../src/fate/vesa.h)
as mode setup. The cleanup selector is stored as a full word of the DPMI
request even though the allocation is recorded in a 32-bit variable.

The buffer transfer and framebuffer mapping build as complete
functions on both Watcom compilers. C supplies the 51 bytes previously
split between two NASM fragments and 120 former inline bytes. The six
segment restores retain 36 inline bytes. The [buffer tests](../tools/check_video_dos_buffer.py)
and [mapping tests](../tools/check_map_video_memory.py) check all 184
instructions, 15 LE pointers and 20 calls on the original and two
placements of the C functions. See the [source and object evidence](BUILD-SOURCE-REFERENCES.md#vesa-video-services).

[Board finalization](../src/fate/finalize_board_state.c) now compiles
as 723 instruction bytes of C in both Watcom versions. The sector queue,
visibility masks, tile checks and six calls to `loadtile` replace the
hand-built frame, register bindings and 82 inline bytes. The argument
is narrowed to a signed short inside the function. Declaring it as a
short parameter instead changes five instruction encodings.

The [board tests](../tools/check_finalize_board_state.py) cover 23 cases,
38 LE references and every instruction on the original and two placements
of the C object. They preserve two details of the demo. A solid wall in
a hidden sector clears the high bit of the byte before the sector mask.
The player sprite selects the byte in the sprite mask, while the ending
wall index selects the bit.

[Wall projection](../src/engine/wall_projection.c) now builds as two
complete functions. Both compilers generate the 3,752 bytes, 152 DATA
references and one call between the functions. The four [split
controls](../experiments/probe_plane_controls.py) remain reproducible.
C replaces 778 inline bytes. Original Build helpers now contain 340
bytes that had matched in C, including 174 in `clearbufbyte`, 96 in
`nsqrtasm` and 70 in `qinterpolatedown16short`. The net drop is 438 inline
bytes. [The entry test](../tools/check_wallmost_entry.py) now executes
26 complete projections and checks the flags, every output column and
the surrounding guards. See the [source evidence](BUILD-SOURCE-REFERENCES.md#wall-projection).

[Board entry](../src/fate/initialize_board_entry.c) now builds as one
513-byte function. Both Watcom versions generate its seven-way palette
switch, including the 28-byte CODE table. The table replaces the separate
assembly file and receives no instruction credit. C replaces 92 inline
bytes. The two-byte Build position copy remains inline. The
[board-entry fixture](../tools/check_initialize_board_entry.py) checks
31 LE relocations and 48 cases on the original and two C placements,
reaching every instruction at each address.

The [projectile update](../src/fate/projectile_update.c) now compiles
to all 651 bytes without inline instructions. The bundled compiler emits
the frame, movement arguments, distance calculation and collision tags.
This replaces 97 inline bytes. Empty Watcom register bindings remain.
The [fixture](../tools/check_update_projectiles.py) checks 42 LE fields
and runs 16 scenarios at the original address and a second placement.
Each run through the suite reaches all 169 instructions, including both
sides of the 256-unit recoil cutoff.

Both Watcom 10.0a and 10.5 build [packet reception](../src/fate/receive_packets.c)
as one 916-byte C function. It replaces 18 sections from seven objects.
Both compilers generate all branches, including checksum ring wrap and
the two-stage ready handshake. The [player synchronization loop](../src/fate/synchronize_network_players.c)
also matches in both versions, with all 335 bytes and 25 LE sites intact.
The [multiplayer link](../experiments/conventional/README.md#linked-multiplayer-gameplay)
connects the reader and polling loops to the network library.
The [receiver test](../tools/check_game_receive_packets.py) checks 104
cases and executes every instruction at an alternate address. Both builds
already counted the full function as compiler-generated.

The complete [PCX screen capture](../src/engine/screencapture.c) matches
all 1,319 bytes under Watcom 10.0a and 10.5. Its object provides 69 DATA
fields, twelve calls and the jump to the five-register restore. The
[38-case replay](../tools/check_screencapture.py) compares the original
with two placements and an independent PCX encoder. It covers linear,
chained and planar reads, palette conversion, open failure, short writes
at every buffer boundary and the original unchecked header write.

The [marker audit](../tools/data/watcom-screencapture-transfer.json)
counts 1,303 compiler-generated bytes and 16 inline bytes for I/O, the
historical multiply helper and local frame release. The 33 earlier slices
still compile as controls. They accounted for 706 compiler bytes and two
inline bytes. The full routine replaces 611 standalone bytes, including
43 branch and exit bytes formerly listed with tables. The net gain is
**597 compiler-generated bytes**.

The [keyboard interrupt](../src/fate/keyboard_interrupt.c) compiles to all
336 bytes with Watcom 10.0a and 10.5. Only the five port instructions are
inline assembly. Watcom emits the interrupt entry, DS reload call, queue
updates and interrupt return. The [552-case replay](../tools/check_keyboard_interrupt.py)
compares the original with two placements of the C object. It tests all
256 input bytes in both scan-code banks, repeated keys, FIFO wraparound,
port order and restoration of the interrupted registers, flags and segments.

The [screen presenter](../src/engine/present_regions.c) compiles as one
1,356-byte function under Watcom 10.0a and 10.5. The object supplies 56
DATA references, 12 relative calls and a jump to the shared register restore.
The [replay test](../tools/check_present_regions.py) checks 88 cases against
the original and two Watcom placements. It checks visible pixels, 64 KiB
bank crossings, timer calls and the VBE requests. The BIOS and protected-mode
entry points are modeled.

The complete function contains 1,215 compiler-generated bytes and 141 inline
bytes. The latter include eight copies, two VGA status polls and the stack
adjustment before the shared exit. All five previous C sources still compile.
The test checks their 34 former placements totaling 174 bytes independently.
The copy helper now emits 48 of those bytes inline. The
[attribution record](../tools/data/watcom-present-regions-transfer.json)
counts each byte once for a net gain of **1,041 compiler-generated bytes**.

The [masked sprite and wall pass](../src/engine/drawmasks_projection.c)
now compiles as a complete 1,289-byte function under Watcom 10.0a and
10.5. It retains all 450 previously verified compiler bytes and adds 729.
Four additional 15-byte copies bring the inline total for this function
to 110 bytes, including projection math and VGA output. All 71 DATA fields,
seven calls and the shared exit are compiler relocations. The
[fixture](../tools/check_drawmasks.py) checks 48 scenarios in the original
image and at two C placements, including clipping, tie breaks, compaction,
wall order, VGA writes and both shared epilogues. Drawing callbacks are modeled.

All 1,159 bytes of the [mouse-held sprite update](../src/fate/mouse_held_sprite.c)
now come from Watcom 10.5 with no inline assembly. The first compilation
supplies the outer body and all seven calls. Two compilations with different
projection temporaries supply the intervening 44 and 30 bytes. The build selects
[four verified ranges](../tools/held_projection.py). The change keeps 514 compiler bytes and replaces 645
assembly bytes. The [replay](../tools/check_mouse_held_sprite.py) checks
97 LE fields and 18 cases including register and stack values at every join.
The final code preserves the order and values of all observed writes.
Three cases reorder independent writes in an unused part of the delta
compilation. The replay checks those differences separately.

The [display initializer](../src/engine/initialize_video_scanline.c)
now compiles as one 883-byte function with both Watcom 10.0a and 10.5.
All 71 LE references and 13 code transfers match. The former 13 slices
contribute 205 of its 825 compiler-generated bytes. Of the remaining
678 bytes, 620 are new compiler output and 58 are inline instructions
for the signature check, BIOS and port I/O. The [fixture](../tools/check_initialize_video.py)
checks 25 scenarios at three placements and seven negative controls.

Watcom 10.0a and 10.5 both reproduce the first 1,067 bytes of
[VESA mode setup](../src/fate/initialize_vesa_mode.c), with 59 LE references
and no inline instructions. The mode-list copy and software framebuffer
setup now compile in the same frame as the probe and both page loops.
This retains 53 compiler-generated bytes, replaces 12 inline bytes and
removes 1,002 standalone bytes. The [video unit](../src/engine/video_unit.c)
now supplies the five-byte jump to the register restore in the ceiling
sprite scanner too. The [fixture](../tools/check_vesa_init.py) checks
all 253 instructions and the private control across 23 scenarios in
four layouts, with twelve negative controls. Unsupported bank sizes
0, 3, 12 and 48 exercise all four default exits.

The [translucent column pair](../src/engine/transcol.c) builds with its
single-column neighbor. This reproduces the shared seven-byte return.
Both Watcom 10.0a and 10.5 emitted the exact 1,129-byte routine and its 99
LE targets. Two six-byte fixed-point multiplies remain inline. The former
[span-length controls](../src/engine/presentation_span_extent.c) still
verify six bytes now owned by the complete function. The net gain was
1,111 compiler-generated bytes.

The earlier [PCX header](../src/engine/capture_pixel_setup.c) and five
[buffer writes](../src/engine/capture_write_full_buffer.c) remain regression controls for the
capture stack frame. Watcom loads the descriptor from the third slot
at all six sites, removing 24 inline bytes. The earlier full-buffer records
had overlooked the four-byte load at each of five sites.

A like-for-like marker audit of `08651072` and this change shows 1,135 more
compiler-generated instruction bytes and 1,135 fewer assembly bytes.
The corrected baseline counted 68,422 known assembly bytes. The review
also measured 3,142 bytes in the text and graphics object and verified
146 one-byte segment overrides. These measurement changes carry no new
source credit.

The [planar scan setup](../src/runtime/graphics_planar_setup.c) supplies 32
verified register-load bytes across four scan paths.

[Graphics port addresses](../src/runtime/graphics_io_ports.c) supply 35 verified
compiler-generated bytes across seven VGA and extended graphics operations.

The [timer vector number](../src/runtime/timer_vector_noop.c) supplies six
verified compiler-generated bytes across three DOS timer vector operations.

[Signed integer packing flags](../src/runtime/floor_exponent_ops.c) now supply
two verified compiler-generated bytes in the extended-number runtime.

[Runtime defaults](../src/runtime/runtime_data_defaults.c) now supply 61 verified
initialized DATA bytes from a packed C object. The verifier checks each field
against the original executable and rejects loader relocations in these ranges.

[DOS descriptor defaults](../src/runtime/dos_descriptor_defaults.c) supply 88
verified DATA bytes, including a self-reference resolved from the compiler's OMF fixup.

[Keyboard translation tables](../src/fate/keyboard_ascii_tables.c) supply 256
verified DATA bytes for the shifted and unshifted scan-code mappings.

[Menu captions](../src/fate/configuration_menu_records.c) and
[main menu captions](../src/fate/main_menu_records.c) supply 935 DATA bytes.
[Graphics mode and timing tables](../src/runtime/graphics_vendor_modes.c) and
their companion tables supply another 179 DATA bytes.

[Floating-point constants](../src/runtime/fp_constants.c) supply 205 verified bytes across 41 loads. Relocated operands remain excluded.

[Floating-point word assignments](../src/runtime/fp_word_constants.c) supply 68 verified bytes across 17 sites.

[Extended exponent assignments](../src/runtime/extended_bit_fields.c) replace eight bytes in binary64 expansion.

[Graphics row copying](../src/runtime/graphics_move_rows.c) now uses three Watcom-generated register-save prologue bytes.

The [binary32 packing model](../src/runtime/pack_single_model.c) supplies the five-byte exponent comparison in the extended square-root special-value path.

[x87 slot address calculations](../src/runtime/fpu_slot_addresses.c) supply 24 additional compiler-generated bytes across six arithmetic handlers.

[DOS descriptor input](../src/runtime/read_descriptor.c) supplies all 275 bytes of `read` in one object. WCC386 now generates 263 bytes, including the 80 previously in standalone assembly. Only the two six-byte DOS interrupt and carry conversions remain inline.

[DOS descriptor output](../src/runtime/write_descriptor.c) supplies all 465 bytes of `write`. The compiler generates 428 bytes. The remaining 37 are DOS services with carry conversion and the dynamic stack operations. Of the former 203 standalone bytes, 192 are now compiler-generated and 11 are inline. The [buffer tests](../tools/check_write_buffer_size.py) exercise seven operations on 1,005 inputs. The [whole-call tests](../tools/check_dos_write.py) exercise 60 cases.

The [DOS open module](../src/runtime/open_file.c) supplies three complete
functions in one 590-byte object. Its 532 compiler bytes include 146
formerly standalone and 54 formerly inline bytes. The other 58 bytes
perform DOS services and carry conversion. The [open tests](../tools/check_dos_open.py)
exercise 70 calls and both LE data targets. The [device tests](../tools/check_set_binary.py)
check four IOCTL outcomes.

The [raw reader](../src/runtime/read_descriptor_raw.c) and
[raw writer](../src/runtime/dos_stream_write.c) now use 135 compiler
bytes and 20 inline bytes. Reusing the DOS register declarations from
[Deer-RE](EXACT-BUILD.md#raw-descriptors-and-file-creation) moved 24 bytes
from inline assembly to C without changing either routine's code.

The [heap field helpers](../src/runtime/heap_region_fields.c) also supply the allocation-count load in the free-list scan.

[Video adapter result codes](../src/runtime/graphics_adapter_results.c) supply 20 assembly bytes across four detection paths.

[Video ROM scan updates](../src/runtime/graphics_rom_scan_step.c) supply 34 assembly bytes across two search paths.

[Presentation plane masks](../src/engine/presentation_plane_mask.c) supply 20 bytes. The former six-byte capture control now runs only in the PCX replay.

[Text scroll count](../src/runtime/graphics_text_scroll_count.c) supplies 15 assembly bytes, including both window bounds.

[Packed-pixel alignment](../src/runtime/graphics_pixel_alignment.c) supplies four assembly bytes.

[Presentation row limits](../src/engine/presentation_row_limit.c) supply nine assembly bytes across three paths.

[Presentation timer ticks](../src/engine/presentation_timer_tick.c) supply 20 assembly bytes across five row paths.

[Presentation byte widening](../src/engine/presentation_byte_value.c) supplies 30 assembly bytes across five paths.

[Presentation queue flag loads and masks](../src/engine/presentation_queue_flag.c) now supply 45 standalone assembly bytes across five paths.

[Presentation queue offsets](../src/engine/presentation_queue_offset.c) now supply 37 standalone assembly bytes across four paths.

[Presentation copy counts](../src/engine/presentation_copy_parts.c) now supply 48 standalone assembly bytes across eight paths.

[Presentation row copies](../src/engine/presentation_row_offsets.c) now supply 94 standalone assembly bytes through indexed loads and pointer arithmetic.

[Interleaved planar loads and stores](../src/engine/nextpage_planar_pairs.c) now use verified C instructions. Another 116 standalone assembly bytes transferred.

[Planar pixel packing](../src/engine/nextpage_planar_pack.c) and [register updates](../src/engine/nextpage_planar_step.c) now supply 132 standalone assembly bytes across four presentation paths.

[Planar page width calculation](../src/engine/nextpage_planar_pair_count.c) now supplies four width loads and shifts. Forty-four standalone assembly bytes transferred.

These earlier PCX fragments are retained as compiler controls only.

[Planar capture reads](../src/engine/capture_read_pixel.c) shared a C-generated pixel call at two sites. Eighteen standalone assembly bytes transferred.

[Full capture buffer writes](../src/engine/capture_write_full_buffer.c) used one C call sequence at five sites. Ninety-five standalone assembly bytes transferred.

[Capture flush completion](../src/engine/capture_flush_complete.c) supplied the cursor reset and write-result comparison in five paths. Thirty-five standalone assembly bytes transferred.

[VGA palette iteration](../src/engine/capture_vga_palette_next.c) used a C-generated index increment and comparison. Seven standalone assembly bytes transferred.

[VGA capture palette setup and reads](../src/engine/capture_vga_palette_byte.c) used C for loop state and byte expansion. Twenty-four compiler bytes and two hardware input/output bytes moved from standalone assembly.

[Graphics cursor steps](../src/runtime/graphics_byte_steps.c) now supply six additional 320-byte cursor adjustments in the column renderers. Thirty-six assembly bytes transferred.

[Legacy capture scaling](../src/engine/capture_scale_coordinate.c) used the compiler-generated multiplication prefix. Three standalone assembly bytes transferred.

[Display dimensions](../src/engine/capture_display_dimensions.c) loaded the width and height in C. Eleven standalone assembly bytes transferred, with both address fixups checked.

[Legacy screen capture geometry](../src/engine/capture_legacy_geometry.c) supplied the coordinate move and width constant from C. Seven standalone assembly bytes transferred.

[Graphics DOS buffer release](../src/runtime/graphics_dos_buffer.c) now passes the selector through compiler-generated register moves. Two inline bytes moved to C, confirmed by marker comparison.

[Graphics DOS buffer allocation](../src/runtime/graphics_dos_buffer.c) now passes the paragraph count through compiler-generated register moves. Four inline bytes moved to C, as confirmed by marker comparison.

[Stream formatting](../src/runtime/format_stream.c) now loads the buffer pointer in C, and [heap release](../src/runtime/near_heap_release.c) calculates the backing address in C. Six inline bytes moved to compiler-generated C. The ordinary objects and marker comparisons confirm both transfers.

The [planar capture](../src/runtime/graphics_capture_plane.c) now uses C for source reads, pointer increments and count adjustment. Nine inline bytes moved to compiler-generated C. The [patterned tail](../src/runtime/graphics_pattern_tail.c) adds two more native bytes. Marker comparisons confirm both transfers.

The [text font setup](../src/runtime/set_standard_text_rows.c) now supplies two matching register constants in graphics mode setup and adapter probing. Ten bytes moved from standalone assembly to C.

The [span drawing code](../src/runtime/graphics_span.c) now supplies three signed local loads in the adapter probe and character renderer. Twelve bytes moved from standalone assembly to C.

The [graphics line setup](../src/runtime/graphics_line_setup.c) now supplies the frame setup and destination move in the text scroll path. Six bytes moved from standalone assembly to C.

The [scroll implementation](../src/runtime/txtscrl.c) now supplies the count tests in the text and graphics paths. Six bytes moved from standalone assembly to C.

The [row mover](../src/runtime/graphics_move_rows.c) now supplies the destination device and width loads. Six bytes moved from standalone assembly to C.

The [row mover](../src/runtime/graphics_move_rows.c) now supplies the device load and saved width around the capture callback. Nine bytes moved from standalone assembly to C.

The [clipped line wrapper](../src/runtime/graphics_clip_wrapper.c) now supplies the four coordinate addresses passed to the clipping routine. Twelve bytes moved from standalone assembly to C.

The [span drawing code](../src/runtime/graphics_span.c) now supplies the signed width load in the solid-span path. Four bytes moved from standalone assembly to C.

The [graphics line setup](../src/runtime/graphics_line_setup.c) now supplies three device step callback loads. Nine bytes moved from standalone assembly to C.

The [graphics line setup](../src/runtime/graphics_line_setup.c) now supplies the signed argument load before the line kernel call. Four bytes moved from standalone assembly to C.

The [stream writer](../src/runtime/dos_stream_write.c), [memory mover](../src/runtime/move_memory.c) and [format converter](../src/runtime/format_value.c) now supply a DOS write-service load, a word-count shift and a saved stack argument. Eight bytes moved from standalone assembly to C.

The [text-mode helpers](../src/runtime/set_standard_text_rows.c) now supply two register-save sequences and a far-word load. Twelve bytes moved from standalone assembly to C.

The [text-row selection](../src/runtime/set_standard_text_rows.c) now supplies 22 additional comparisons and font parameter loads from compiled C. This moves 104 bytes out of standalone assembly.

The [text-font setup](../src/runtime/set_standard_text_rows.c) now supplies the cursor shape mask from compiled C. Six bytes moved from standalone assembly to C.

The graphics line buffer and text-row selection now reuse compiled byte loads, a signed argument load and a register comparison. The clipping path also shares the second outcode load. Thirty bytes moved from standalone assembly to C.

The [glyph renderer](../src/runtime/draw_text_character.c) now supplies the font-height comparison and a repeated horizontal-position load from compiled C. Eight bytes moved from standalone assembly to C.

The [text scrolling path](../src/runtime/txtscrl.c) now shares the compiled direction comparison with the graphics path. Four bytes moved from standalone assembly to C.

The [text carriage-return helper](../src/runtime/txtout.c) supplies the initial output-enabled register load. Five bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The graphics routines now reuse nine verified C-generated stack loads and epilogues. Thirty-six bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The [line opcode emitter](../src/runtime/graphics_line_emit.c) now supplies the subtraction and addition prefixes. Sixteen bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The [line argument setup](../src/runtime/graphics_clip_wrapper.c) supplies two additional push and signed-load sequences. Ten bytes moved from standalone assembly to C. The exact executable and all 505 fixtures pass.

The [line opcode emitter](../src/runtime/graphics_line_emit.c) now supplies three byte stores and pointer increments. Twelve bytes moved from standalone assembly to C. The exact executable and all 505 fixtures pass.

The [graphics row mover](../src/runtime/graphics_move_rows.c) supplies the identical frame allocation instruction in the line renderer. Four additional bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The [text-row frame](../src/runtime/move_text_rows_frame.c) now supplies the BIOS page address adjustment and signed load. Seven bytes moved from standalone assembly to C. All 505 fixtures and the exact executable pass.

The [text-row frame](../src/runtime/move_text_rows_frame.c) now supplies the saved step and count as well as the entry frame. The complete executable remains byte-identical.

The [graphics row mover](../src/runtime/graphics_move_rows.c) now uses the full EAX result of the row measurement call. This restores five additional compiler-generated bytes.

The graphics row mover now uses three additional compiler-generated register loads, replacing ten assembly bytes. The full executable remains byte-identical.

The interleaved capture now selects its initial plane through a C argument. The complete compiled routine remains byte-identical.

The [even-plane capture](../src/runtime/graphics_capture_even.c) uses a C byte assignment for two previously inline bytes. The complete compiled routine remains byte-identical.

The [CGA upward bank steps](../src/runtime/graphics_cga_up.c) now use C word subtraction and addition for 20 previously inline bytes. Both complete compiled routines remain byte-identical.

Existing compiled operations now cover 135 additional bytes across 42 graphics and runtime sites. Split entry addresses and historical CRT ownership were reconciled. The optional CRT selection now supplies 3,604 bytes.

The [graphics register operations](../src/runtime/graphics_register_ops.c) supply 133 compiler-generated bytes across 56 sign extensions, clears and arithmetic operations. All 505 fixtures pass.

The [graphics byte operations](../src/runtime/graphics_byte_operations.c) now supply 92 compiler-generated bytes across 46 mask, counter and byte-complement operations. All 505 fixtures pass.

The [graphics offset helpers](../src/runtime/graphics_span_offsets.c) supply 42 compiler-generated bytes across 14 arithmetic and scaling operations. Rendering source evidence now uses GitÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢s LF line endings.

The [banked cursor steps](../src/runtime/graphics_bank_cursor.c) now use 35 compiler-generated bytes for seven 16-bit offset adjustments. The remaining steps retain their original encodings. All 505 fixtures and the exact executable pass.

The [bank-state accessor](../src/runtime/graphics_bank_shift_state.c) now supplies 80 compiler-generated bytes across 16 banked graphics paths. The SS prefixes remain in assembly. The linked executable and all 505 fixtures pass.

The [graphics action helpers](../src/runtime/graphics_action_state.c) now supply 105 compiler-generated bytes across 15 reads and comparisons. Segment and operand prefixes remain in assembly. The linked executable and all 505 fixtures pass.

Bank-shift reads and comparisons in four selectors now use compiled C helpers.
These placements remove another 26 standalone assembly bytes.

Ten additional graphics bank selectors share the compiled bank-state
comparison and store. Together with the controller selector, these placements
remove 141 standalone assembly bytes.

The graphics controller bank selector now shares the CRTC selector's compiled
bank-state comparison and store. Eleven bytes moved out of standalone assembly.

The graphics line buffer now reuses the compiler-generated row alignment from
[graphics row movement](../src/runtime/graphics_move_rows.c). The adapter probe
also reuses two register clears, removing nine standalone bytes in total.

The video adapter probe now reuses verified C-generated register clearing and
save/restore sequences, removing 16 standalone assembly bytes.

Ten graphics setup paths now reuse verified compiler-generated immediate loads
from the existing BIOS and graphics C functions. This removes 50 standalone
assembly bytes without introducing new inline instructions.

Three packed-pattern paths now reuse the compiler-generated byte count from
[fill pattern retrieval](../src/runtime/graphics_fill_pattern.c), removing
15 standalone assembly bytes.

Seven additional VGA port loads in planar writes and extended mode setup now
use compiler-generated C. The [controller data port](../src/runtime/graphics_controller_port.c)
helper supplies four loads and planar write setup supplies the other three.
This removes 35 standalone assembly bytes.

Six additional graphics paths reuse the compiler-generated VGA controller
port load from [capture setup](../src/runtime/graphics_capture_prepare.c).
This removes 30 standalone assembly bytes.

The left and right planar scans reuse the compiler-generated VGA controller
port load from [capture setup](../src/runtime/graphics_capture_prepare.c).
This removes ten standalone assembly bytes.

The [planar tail](../src/runtime/graphics_planar_tail.c) now owns the final
masked pixel write. Three of its 19 bytes are compiler-generated and 16 remain
inline for register and VGA operations.

The [planar write setup](../src/runtime/graphics_planar_write_prepare.c) now
has a C owner. Seventeen of its 33 bytes are compiler-generated, with the
remaining register transfers and VGA I/O retained inline.

The initial [VGA palette upload](../src/fate/write_vga_palette.c) transfer
replaced 27 standalone assembly bytes with 13 compiler-generated bytes and
14 inline bytes. The current DAC index write brings the compiler count to 14.

The [graphics clip intersection](../src/runtime/graphics_clip_helpers.c) now
performs the signed division and denominator doubling in C, removing five
inline bytes with the original instructions preserved.

The [graphics clip intersection](../src/runtime/graphics_clip_helpers.c) now
compiles the endpoint register transfer and signed position load in C,
removing seven more inline bytes.

The [graphics clip intersection](../src/runtime/graphics_clip_helpers.c) now
also subtracts the signed endpoint positions in C, removing two inline bytes.

The [graphics clip intersection](../src/runtime/graphics_clip_helpers.c) now
uses the compiler's signed absolute-value intrinsic and register assignments,
removing nine inline bytes with the original instruction sequence preserved.

The [monochrome adapter probe](../src/runtime/graphics_mono_detection.c) now
masks the Hercules status in C, removing two inline bytes. The original
instruction sequence and executable remain exact.

The [graphics interrupt bridge](../src/runtime/upload_bios_palette.c) now
initializes ECX in C, removing two inline bytes while preserving instruction order.

The text display reset now combines the palette index and attribute in C,
removing two further inline bytes. The generated instructions match exactly.

The [text display reset](../src/runtime/set_video_mode.c) now compiles the
per-iteration BIOS register setup in C, removing 11 inline bytes. The full
executable matches and all 505 fixtures pass.

The [FPU type selection](../src/runtime/spawn_fpu_callbacks.c) matches 13 bytes,
including the conditional callback and its relative reference.

The [FPU probe type test](../src/runtime/spawn_fpu_callbacks.c) supplies the
two-byte register test. The following branch remains in assembly.

The [FPU probe type load](../src/runtime/spawn_fpu_callbacks.c) matches six
additional bytes and the original data reference.

The [FPU probe update](../src/runtime/spawn_fpu_callbacks.c) now compiles the
nine-byte update guard together with both stores. The original branch and all
three data references match.

The [FPU probe presence store](../src/runtime/spawn_fpu_callbacks.c) matches six
additional bytes and their data relocation using a high-byte register binding.

The [FPU probe update](../src/runtime/spawn_fpu_callbacks.c) supplies the two
status-byte stores in 12 compiler-generated bytes. Both data references match
the original executable.

The [heap resize path](../src/runtime/near_heap_resize.c) now computes the backing address and page rounding in C, removing eight inline bytes. The full build and 499 fixtures pass.

The [heap rounding helper](../src/runtime/heap_request_rounding.c) now masks and clears the size bytes in C, removing 11 inline bytes. The full build and 499 fixtures pass.

The [format converter](../src/runtime/format_value.c) now initializes and advances length scans in C, removing eight inline bytes. The full build and 499 fixtures pass.

The [stream formatter](../src/runtime/format_stream.c) also binds the flush argument in C, removing two inline bytes. The full build and 499 fixtures pass.

The [stream formatter](../src/runtime/format_stream.c) now expresses mode handling and status restoration in C, removing 47 inline bytes. The full build and 499 fixtures pass.

The [hex formatter](../src/runtime/format_numeric.c) and [stream formatter](../src/runtime/format_stream.c) now use C register bindings for four more bytes. The full build and 499 fixtures pass.

The [segmented scans](../src/runtime/bounded_far_strlen.c) and [fixed-point formatter](../src/runtime/format_numeric.c) now bind their entry registers in C, removing 12 inline bytes. The full build and 499 fixtures pass.

The [radix formatter](../src/runtime/ltoa.c) now binds its output and radix in C after frame setup, removing four inline bytes. The full build and 499 fixtures pass.


[The fixed-point formatter](../src/runtime/format_numeric.c) now sets up the radix and integer registers in C, removing nine inline bytes. The stack load remains inline.

[The substring search](../src/runtime/strstr.c) now uses the Watcom strlen intrinsic to measure the needle, removing ten inline bytes. The complete public still matches.

[The hexadecimal formatter](../src/runtime/format_numeric.c) now uses the Watcom strlen intrinsic for its scan. Both public bodies still match.

[The hexadecimal formatter](../src/runtime/format_numeric.c) now initializes the scan value and adjusts the count in C. The scan instruction remains inline.

[The hexadecimal formatter](../src/runtime/format_numeric.c) now initializes its scan count in C, removing three inline bytes. Both formatter publics retain their original code.

[The DOS search status helper](../src/runtime/dos_search_status.c) now clears the result in C. Both carry paths retain the original branch layout.

[The float widening helper](../src/runtime/software_float_widen.c) now clears the infinity result in C, removing two inline bytes. The shared return transfer remains inline.

[The float widening helper](../src/runtime/software_float_widen.c) now doubles the low word in C. The carry-dependent high-word rotation remains inline.

[The float widening helper](../src/runtime/software_float_widen.c) now clears its subnormal counter in C, removing two inline bytes. The complete public still matches.

[The software float truncation helper](../src/runtime/software_float_truncate.c) now uses C subtraction for its two-byte register clear. The marker comparison verifies the complete helper.

[Stream allocation](../src/runtime/allocate_stream.c) now computes the recycled-stream flag in C. The complete 168-byte public and its fixups remain unchanged.

[ASCII case comparison](../src/runtime/compare_ascii_case.c) now uses C byte assignments for eight previously inline instruction bytes. Both public bodies and their fixups remain unchanged.

The [coordinate readers](../src/runtime/graphics_coordinate_reads.c) and existing clipping context supply eight additional compiler-generated bytes.

The [extended-field stores](../src/runtime/extended_field_stores.c) and existing writers supply 41 compiler-generated bytes at 12 sites. Their [768 comparisons](../tools/check_extended_stores.py) verify memory, registers and flags.

The [extended-field readers](../src/runtime/extended_more_fields.c) and existing readers supply 278 additional compiler-generated bytes at 86 sites. Their [5,504 comparisons](../tools/check_more_extended_fields.py) check register and flag preservation.

The [floating-point word operations](../src/runtime/fp_immediate_ops.c) supply 177 compiler-generated bytes at 38 sites. The [register checks](../tools/check_fp_immediate_ops.py) cover arithmetic, masks and shifts.

The [extended bit operations](../src/runtime/extended_bit_ops.c) supply 129 compiler-generated bytes at 30 sites. Their [6,048 checks](../tools/check_extended_bit_ops.py) verify results and register preservation.

The [extended sign operations](../src/runtime/extended_sign.c) supply 24 compiler-generated bytes at six sites.

The [exponent biases](../src/runtime/exponent_constants.c) supply ten compiler-generated bytes in the signed integer conversion.

The [unsigned word operations](../src/runtime/integer_word_ops.c) supply 20 compiler-generated bytes at ten sites. The [8,000 checks](../tools/check_integer_word_ops.py) verify register results.

The [extended-value writer](../src/runtime/extend_single_store.c) supplies nine additional compiler-generated bytes in the binary64 conversion.

The remaining [x87 slot address helpers](../src/runtime/fpu_slot_addresses.c)
supply 40 compiler bytes at ten sites. The [address checks](../tools/check_x87_slot_addresses.py)
verify address results and preserved registers. Field copies now run inside
the full handlers and use [shared register bindings](../src/runtime/emureg.h).

The [narrowing register helpers](../src/runtime/narrow_fields.c) supply
17 compiler-generated bytes for exponent rebasing and result packing.
The [replay](../tools/check_narrow_fields.py) checks 5,000 register contracts.

The [float widening routine](../src/runtime/software_float_widen.c) now uses
compiler-generated C for magnitude extraction, infinity setup and three
subnormal operations, the signed shift and the low-word mask. The ordinary
object retains the original 86 bytes. The marker comparison measures 19 inline
bytes, three fewer than the preceding source shape.

The [full marker audit](../tools/data/watcom-attribution-audit.json) supersedes
the earlier carried attribution totals. It leaves 4,408 bytes in unresolved
measurements unattributed. These bytes may include assembly. Compiler tables
and alignment are listed separately.

The [extended-number floor model](../src/runtime/floor_extended.c) supplies
six compiler-generated bytes for the register save, negation and return.
The [replay](../tools/check_floor_extended.py) checks 20,264 boundary and
randomized cases. The remaining instructions retain their assembly ownership.

The [x87 dispatch tables](../src/runtime/fpu_dispatch_tables.c) supply 704
CODE bytes through 176 Watcom function-pointer relocations. The
[binder](../tools/bind_x87_dispatch.py) resolves the named handlers using the
existing placement registry and checks every target against the original LE
relocation inventory.

The [binary64 narrowing draft](../src/runtime/double_to_float.c) supplies
23 compiler-generated bytes for the exponent test, rounding addition and
range comparisons. The remaining instructions retain their assembly placement.
The [replay](../tools/check_double_to_float.py) compares the complete compiled
draft with the original across 5,050 inputs and checks preserved registers.

The [segment-limit update](../src/runtime/update_segment_limit.c) matches
38 bytes, adding 14 compiler-generated bytes to the previous attribution.
The [descriptor replay](../tools/check_segment_limit.py) checks 132 cases.
Seven bytes use the selector-limit operation inline.

The [heap dispatch](../src/runtime/dispatch_heap_growth.c) and
[limit check](../src/runtime/check_heap_growth_limit.c) match 65 bytes, with
three inline bytes for the stack request load. The [shared-frame replay](../tools/check_heap_dispatch.py)
checks 32 extender, hook and limit combinations.

The [heap-list scan](../src/runtime/find_growth_region.c) matches all 33
bytes, including the head load, saved span and loop branches. Six bytes are
inline for the shared frame. The [replay](../tools/check_growth_scan.py) covers
128 list and boundary cases.

The [far-memory move draft](../src/runtime/far_move.c) passes
[504 protected-mode comparisons](../tools/check_far_move.py), including
overlap and distinct selectors. Seven compiler-generated frame bytes match.
The remaining body retains its assembly placement.

The [DOS break adjustment](../src/runtime/adjust_break.c) supplies 129 additional
verified bytes, including 13 inline interrupt bytes. The [modeled
comparisons](../tools/check_adjust_break.py) cover 484 combinations of extender
type, allocation outcome and requested size.

The [string concatenation intrinsic](../src/runtime/strcat_segmented.c)
now supplies all 47 matching C bytes from a single 51-byte object.
The demo uses a 55-byte implementation with a longer conditional jump.
The two branch encodings still account for eight assembly bytes.
This partial match stays out of the [complete string link](../experiments/conventional/README.md#linked-strings-and-memory).

The former string helper unit also supplied [bounded copy](../src/runtime/strncpy.c),
[bounded comparison](../src/runtime/strncmp.c) and [pairwise copy](../src/runtime/strcpy.c).
These routines now build as complete objects. All previous compiler bytes
survive, and WCC386 supplies two more by saving and restoring ECX.
The [character table](../src/runtime/character_types.c) replaces 257 assembly
DATA bytes. The [runtime test](../tools/check_runtime_strings.py) checks
every table entry and 260 calls, including short copies, comparisons of
unsigned characters, decimal overflow and unaligned fills.

The [four-plane capture wrapper](../src/runtime/graphics_capture_four.c) supplies 15 compiler-generated bytes and six inline bytes. The two-byte loop branch remains in assembly.

The [even-plane capture wrapper](../src/runtime/graphics_capture_even.c) supplies 16 compiler-generated bytes and eight inline bytes, with all three calls bound to their original destinations.

The [planar replacement loop](../src/runtime/graphics_bitcopy_loop.c) now supplies five compiler-generated bytes and 15 inline bytes. Six branch bytes remain in assembly.

The planar byte loops for [AND](../src/runtime/graphics_bitand_loop.c), [OR](../src/runtime/graphics_bitor_loop.c) and [XOR](../src/runtime/graphics_bitxor_loop.c) now supply nine compiler-generated bytes and 33 inline bytes. Their six branch bytes remain in assembly.

[DOS shell strings](../src/runtime/system_shell_strings.c) supply 78 verified initialized DATA bytes. CODE attribution is unchanged.

The graphics adapter probe, font entry and legacy mode checks reuse 38 additional verified bytes from existing C objects.

The legacy graphics mode path reuses 12 verified bytes of the VBE BIOS setup, including six inline interrupt bytes.

The [VGA register probe](../src/runtime/graphics_vga_register_probe.c) supplies 129 verified bytes, including 27 inline port I/O bytes. Its [42 modeled comparisons](../tools/check_graphics_vga_register_probe.py) cover register and bank responses.

The [text character renderer](../src/runtime/draw_text_character.c) adds 186 compiler-generated bytes. Its [120 comparisons](../tools/check_draw_text_character.py) cover text memory, glyph sizes, drawing modes and device callbacks.

The [bitmap selectors](../src/runtime/bitmap_select.c) supply 84 compiler-generated bytes. Eight original SS prefixes remain in assembly. The [selector check](../tools/check_bitmap_select.py) verifies writes with distinct DS and SS bases.

The [graphics row mover](../src/runtime/graphics_move_rows.c) supplies 175 verified bytes, including two inline bytes. Its [117 comparisons](../tools/check_graphics_move_rows.py) cover modeled callbacks and stack limits.

The 741,347-byte executable remains byte-identical to the pinned image, including LE relocations. SHA-256: `61df230ffb83629764f8c2656f068c6fbcfa17d5180eafb660504b6069a0906f`.

The [planar capture routine](../src/runtime/graphics_capture_plane.c) supplies six compiler-generated shift bytes and 32 inline bytes. Eight branch and test bytes remain in standalone assembly.

The [interleaved capture path](../src/runtime/graphics_capture_interleaved.c) supplies 18 compiler-generated bytes and 36 inline bytes. Six branch and frame bytes remain in assembly.

The [planar span finish](../src/runtime/graphics_planar_finish.c) supplies eight compiler-generated bytes and 15 inline bytes, including the partial-byte mask.

The [whole-byte planar setup](../src/runtime/graphics_planar_whole.c) supplies six compiler-generated shift bytes and ten inline bytes.

The [CGA row steps](../src/runtime/graphics_cga_up.c) supply six compiler-generated bytes and 52 inline bytes. The original carry branches remain in assembly. The [2,072 modeled comparisons](../tools/check_graphics_cga_up.py) check register and flag behavior.

The [patterned planar tail](../src/runtime/graphics_pattern_tail.c) supplies five compiler-generated bytes and 37 inline bytes. The original branches remain in assembly and the transparency reference is verified.

The [patterned whole-byte loop](../src/runtime/graphics_pattern_whole.c) supplies ten compiler-generated bytes and 37 inline bytes. Its [260 modeled comparisons](../tools/check_graphics_pattern_whole.py) cover VGA writes and register behavior.

The [CRTC bank selector](../src/runtime/graphics_crtc_bank.c) supplies three compiler-generated bytes and 17 inline port I/O bytes. Its [3,072 comparisons](../tools/check_graphics_crtc_bank.py) check bank state and port transactions.

The [dword fill draft](../src/runtime/fill_dwords.c) supplies 50 compiler-generated alignment, store and return bytes. Its [3,104 comparisons](../tools/check_fill_dwords.py) check memory and preserved registers across alignments and counts.

The [byte fill draft](../src/runtime/fill_bytes.c) supplies 19 compiler-generated alignment, call and tail bytes. Its [2,064 comparisons](../tools/check_fill_bytes.py) check memory and preserved registers.

The [CRT argument initializer](../src/runtime/initialize_arguments.c) supplies new compiler-generated setup and publication spans. Its [618 comparisons](../tools/check_initialize_arguments.py) cover parsing, allocation failure and preserved registers.

The [double-precision rounding model](../src/runtime/round_double_model.c) adds 13 compiler-generated bytes. Its 20,216 comparisons check the stored significand and rounding mask.

The [extended-number clearing helper](../src/runtime/clear_extended_number.c) adds 19 compiler-generated bytes. Its 1,000 comparisons check the zero stores and adjacent memory.

The [extended indefinite-value helper](../src/runtime/set_extended_indefinite.c) adds 23 compiler-generated bytes. Its 1,000 comparisons check the result and adjacent memory.

The [extended-field readers](../src/runtime/extended_fields.c) add 9 compiler-generated bytes in the square-root entry. Their 13,000 comparisons check the register results.

The [additional field readers](../src/runtime/extended_fields.c) supply 127 more compiler-generated bytes across floating-point runtime paths.

The [path builder](../src/runtime/spawn_path.c) clears its saved separator
in C, replacing two inline bytes verified with the original compiler flags.

The [heap release](../src/runtime/dos_free.c) now generates 86 of its 94
bytes. The pointer move, DS read and high-byte clear compile from C.
Eight inline bytes save, load and restore EBP. The [release tests](../tools/check_dos_free.py)
check all 35 instructions at two placements across 96 cases.

The [format conversion](../src/runtime/format_value.c) generates the decrement
in C. The [reviewed transfer](../tools/data/watcom-format-transfer.json) checks
ordinary object identity because marker insertion changes scheduling here.

The heap growth store now compiles from C with two fewer inline bytes.
Corrected diagnostic branch targets also measure additional heap routines.
The attribution table includes those newly measured bytes.

The x87 dispatch object supplies 248 near pointers across twelve tables.

The [extended comparison model](../src/runtime/compare_extended_model.c) supplies five native bytes for the unordered result. Its [15,184 comparisons](../tools/check_compare_extended.py) cover boundary values and seeded random inputs.

The [extended comparison field helpers](../src/runtime/extended_compare_fields.c) supply 27 native bytes for sign reads, magnitude aggregation and field comparisons. Their [10,000 checks](../tools/check_extended_compare_fields.py) verify register results and preservation.

The [binary64 packer](../src/runtime/pack_double_model.c) also supplies the explicit high significand bit at six extended-runtime sites, adding 30 native bytes.

The [binary64 expansion model](../src/runtime/extend_double_model.c) passes 3,760 comparisons, including signed zero and NaN notification. Its exponent-limit comparison reuses five verified native compiler bytes.

The DOS open path now reuses 11 native compiler bytes for the register-save frame and variadic mode cursor.

The DOS open and read return paths now reuse 11 native compiler bytes for register restoration.

The [signed integer expansion model](../src/runtime/extend_integer_model.c) passes 20,100 comparisons. Its native save and return sequences replace seven standalone bytes.

The [binary32 expansion model](../src/runtime/extend_single_model.c) passes 22,560 comparisons, including return registers and preserved frame. Five native save and restore bytes replace standalone assembly.

The [floor sign-byte reader](../src/runtime/floor_exponent_ops.c) supplies three native compiler bytes in the signed conversion. The integer packing entries also use four compiler-generated bytes for their width limits and three for sign extraction. The complete executable remains byte-identical.

The [flat allocator model](../src/runtime/heap_allocator_model.c) passes 8,268 differential comparisons. Its native request addition and alignment supply five previously unattributed bytes.

The [heap field accessors](../src/runtime/heap_region_fields.c) establish native compiler provenance for 53 previously unattributed bytes in the allocation search and split paths.

## CODE attribution

<!-- code-attribution:start -->
| CODE attribution (bundled Watcom 10.5) | Bytes | Percent |
| --- | ---: | ---: |
| Compiler-generated instructions | 374,903 | 90.417% |
| Compiler tables and alignment | 5,331 | 1.286% |
| Inline assembly in C objects | 14,852 | 3.582% |
| Standalone assembly, tables and alignment | 19,553 | 4.716% |
| Precompiled libraries | 0 | 0.000% |
| Unattributed code | 0 | 0.000% |
| **Total CODE** | **414,639** | **100.000%** |

**Remaining assembly is 34,405 bytes (8.298% of CODE).**
This combines standalone and inline assembly from source. Precompiled libraries count separately.

The audit accounts for every CODE byte, including tables and alignment.
The audit is recorded in `tools/data/watcom-attribution-audit.json`.
<!-- code-attribution:end -->

The bundled build uses the recovered Watcom 10.5 compiler. Its hash and version banner are verified. The original game compiler version remains unconfirmed. The optional Watcom 10.0a build requires a separate local installation. See [compiler recovery](WATCOM-105-RECOVERY.md).

General [graphics line clipping](../src/runtime/graphics_clip_helpers.c) now credits 294 compiler-generated bytes of 349. Its 1,206 bounded comparisons execute the original clipping helpers.

The [patterned line clipping wrapper](../src/runtime/graphics_clip_wrapper.c) contributes 120 compiler-generated bytes. Its 696 bounded comparisons cover clipping, phase rotation and callback changes.

The [graphics span draft](../src/runtime/graphics_span.c) passes 240 bounded device-callback cases and contributes 112 exact bytes, including six inline bytes for the screen pointer.

The [CGA two-bit address draft](../src/runtime/graphics_cga_two_bit.c) passes 264 bounded cases and contributes 74 exact bytes, including seven inline rotation bytes.

The alternate [text-row mover frame](../src/runtime/move_text_rows_frame.c) passes 36 segmented-memory cases and contributes the exact 12-byte entry frame. The complete linked executable remains byte-identical.

The heap free-list insertion decision matches 38 bytes, including 24 inline bytes. The full executable and relocation inventory remain exact.

The DOS append seek now reuses 22 bytes from the stream-write C object, including eight inline interrupt and carry conversion bytes.

Three DOS write flush slices reuse another 28 bytes, including 18 inline interrupt and carry conversion bytes.

The DOS open path reuses a 12-byte default mode check with its data relocation verified.

The DOS read mode error now uses 15 compiler-generated bytes from the existing descriptor error path, including its verified call.

The allocator now reuses 59 compiler-generated bytes for the minimum size, region selection and largest free block update, with all data references verified.

The allocator now also matches the 27-byte region allocation call sequence, including two inline selector bytes and three verified relocations.

The allocator result path adds ten compiler-generated bytes for clearing the heap flag and returning the result.

The allocator request alignment and retry-state setup add seven compiler-generated bytes.

The allocator request guard adds eleven compiler-generated bytes, including the zero and overflow checks.

New heap region initialization reuses 17 bytes, including six inline stack access bytes and a verified call.

The contiguous heap check contributes eleven compiler-generated bytes.

The DOS text reader adds nineteen compiler-generated bytes for byte classification and copying.

The DOS text EOF rewind adds sixteen compiler-generated bytes, including the verified seek call.

The DOS filename space-skipping loop now matches eight compiler-generated bytes in full.

The DOS open mode mask and sharing combination add seven compiler-generated bytes.

The DOS open service and handle check contribute nineteen bytes, including six inline interrupt conversion bytes.

The DOS existing-handle access checks add fifteen compiler-generated bytes, including the verified terminal query.

The incompatible DOS open path matches 25 bytes, including six inline close service bytes and the verified error call.

DOS truncation and creation add 28 bytes, including twelve inline interrupt conversion bytes.

The DOS read error translation adds ten compiler-generated bytes, including the verified error call.

The bundled audit accounts for the full 414,639-byte CODE segment. The latest bundled marker retry audit measured 13,579 routines; 291 routine bytes across 13 routines remain unresolved, and 1,097 non-routine bytes remain unattributed. It recovered the formerly unresolved `setview_` marker attribution; the audit does not separately classify compiler-generated tables. The CGA, planar, banked and Hercules device tables now use 1,360 C DATA bytes with 324 verified callback relocations.

The adapter classes, palette, fill patterns and coordinate defaults now use 209 verified C DATA bytes.

The packed blit wrappers replace 38 standalone bytes with 22 compiler bytes and 16 inline bytes, including three verified call destinations. The two packed-pixel readers replace 30 standalone bytes with 20 compiler bytes and ten inline bytes. Their three spans preserve the original register and flag behavior. Three planar controller port setups add 18 compiler-generated bytes. The preceding runtime reuse adds 44 bytes of DOS memory and graphics setup, including 19 inline bytes. The current bundled C inventory has 13,949 placements covering 357,152 bytes (86.136%). Three additional `nextpage_` slices now come from a Watcom C object: `shl eax,4` (3 bytes), the framebuffer store (6 bytes), and the loop increment (3 bytes). Each span matches the pinned executable with no relocations. The optional 10.0a figures carry forward their last audited split and subtract these slices, both existing `nextpage_` tails, the two line-renderer slices, three profile-one slices, the inventory-panel epilogue, the reused BIOS setup slice, the far-copy kernel, the DPMI allocation slice, the profile-one short-walk range check, the two mouse-input delta clamps, the CGA pixel-address prefix and the encounter tables from assembly. The 58-byte relocated IPX slice, the 32-byte video DOS slice and the 190-byte input-selection spans are not credited to the optional split. Four bytes across the socket-open and socket-failure slices are inline `int 0x7a` instructions; the other 133 IPX bytes are compiler-generated. Known assembly including inline assembly is 76,788 bytes (18.519%). Counting all unattributed bytes as assembly gives a conservative bundled remainder of 78,176 bytes (18.854%) and the carried-forward optional estimate of 79,769 bytes (19.238%), before the new video setup slices.

The original [video setup slices](../src/engine/initialize_video_scanline.c) supplied 205 compiler-generated bytes in `initialize_video_mode_`: the scanline loop, zero offset, pitch and height loads, and page count setup, update and clamping, picking center initialization, video mode number storage, and view and brightness setup. The slices preserve the signed row bound, wrapping offset arithmetic and all twenty-two LE references. The complete executable remains exact.

The former masked sprite slices included a five-byte copy count and nine-byte source setup. Both remain compiler-generated in the complete function.

The held-sprite C object now supplies an additional 11-byte entry guard at `0x111e2`. It contains a direct conditional branch and the `0x200` input value, with no relocations. The branch rejoins exactly at the end of the already-matched spawn-motion C span; the branch and join targets are pinned in the context verifier.

The existing path-motion C object also supplies the eight-byte `sector_lotag` load at `0x19beb`. Its OMF data fixup resolves to the original LE target, so the assembly owner no longer claims those instruction bytes.

The existing profile-one movement C object supplies three more exact compiler spans: the 12-byte guarded attack-frame check, a six-byte `ticks_per_step` load and a 10-byte `target_distance` comparison. Their data fixups resolve to the same LE targets, and the adjacent short/near branches retain their original bytes.

The other-font configuration now reuses a 52-byte slice from the already reconstructed `configure_ega_text_font_` Watcom object. It contains 30 compiler-generated bytes and 22 inline-assembly bytes for the same input preservation and BIOS service sequences. It has no fixups and matches the target at `0x712bc`. The assembly verifier splits the original routine into its 9-byte prologue and 151-byte suffix so C and assembly coverage do not overlap.

The text-row mover now reuses 25 compiler-generated bytes from the existing `_fmemcpy_` implementation in [`far_memory_copy.c`](../src/runtime/far_memory_copy.c). The exact interior slice at `0x6f980` copies through DS:ESI to ES:EDI, restores ES and EDI, and has no relocations. Its verified assembly owner is split into a 185-byte prefix and 16-byte suffix. The staged exact build passes with gameplay smoke skipped.

The encounter spawn coordinates and repeat counts now use the 128-byte `SpawnPosition` and 32-byte `SpawnRepeats` C initializers already present in [`encounter_spawn.c`](../src/fate/encounter_spawn.c). Both object CODE slices match the linked table bytes and contain no relocations. The inventory builder now supports hash-pinned nonroutine CODE slices by object segment and offset; the full image remains exact.

The DPMI allocation path in `sbrk_` now reuses 29 bytes from `allocate_dpmi_heap_` in [`near_heap_allocate.c`](../src/runtime/near_heap_allocate.c). The slice contains 18 compiler-generated bytes and 11 inline-assembly bytes. Its short branch exits at the next retained instruction; all LE fixups remain in the 69-byte prefix or the 93-byte suffix. The C and assembly inventories are disjoint.

The existing [`get_vesa_mode_info_`](../src/fate/vesa_bios.c) object now supplies 32 compiler-generated bytes of the video DOS copy and DPMI-call sequence. Its `_video_dos_segment` data relocation and both external calls resolve to the pinned addresses. The later complete buffer function above includes this sequence and both surrounding fragments.

The profile-one short-walk-cycle range check reuses 20 compiler-generated bytes from the existing `profile_one_mode_one_` object. Its two signed range branches are instruction-aligned, have no fixups and keep their original destinations. The C and assembly inventories remain disjoint.

The input-forward lower clamp reuses 18 compiler-generated bytes from the existing `collect_input_actions_context_` object. The matching span includes its local lower-bound branch and ends after the upper-bound compare; the next branch and all LE references stay in the retained assembly spans. A second 13-byte lower-clamp slice for mouse-turn input comes from the same verified object. Its signed branch reaches the matching compare, and the retained upper-bound branch and LE references remain in assembly.

The input-selection routine reuses three compiler-generated spans from `collect_input_actions_context_`: an 18-byte forward upper clamp, a 27-byte strafe-left key guard and a 12-byte key-action load/input-action store. The cursor context supplies a fourth span, a 10-byte signed `input_turn` load and delta scale. These ranges are instruction-aligned and byte-exact; all ten DATA relocations resolve to the pinned addresses. The retained assembly is split around them. The optional Watcom 10.0a estimate does not credit these slices because its build already compiles the full input routine from C.

The cursor context now supplies three more 9-byte keyboard-choice spans: the forward test and load, the strafe load and bound compare, and the turn load and bound compare. Each span matches compiler output and the pinned target bytes, with its LE data relocation verified. The C and assembly inventories split around these spans, reducing standalone assembly by 27 bytes; the optional 10.0a estimate is unchanged.

A further 20-byte cursor-context span loads the mouse delta, button word and vertical motion. All three instruction boundaries and LE data relocations match the pinned image. The input fixture installs and verifies it, moving another 20 bytes from standalone assembly; the optional 10.0a estimate remains unchanged.

The same cursor context supplies a 15-byte signed forward-input delta sequence, including its LE reference. The range is bounded by complete instructions in the object and target, and its C owner is checked by the input fixture.

A 12-byte strafe-commit slice from the cursor context stores the clamped value and loads the adjacent key byte. Both LE relocations match and the assembly span ends at the C boundary. The input fixture validates its placement.

Three further cursor-context spans recover a 10-byte delta adjustment and two 9-byte signed map-coordinate operations. The pair of map references is verified against the executable relocations; the 10-byte range needs no fixups. All three ranges use complete object and target instructions and pass the input placement fixture.


The keyboard-turn output clamp reuses 17 compiler-generated bytes from the existing `collect_input_mouse_` object. This instruction-aligned span covers the signed lower-bound branch through the upper-bound compare; the upper-bound branch and surrounding LE references stay in assembly.

The bundled build also reuses 17 compiler-generated bytes for the keyboard-turn clamp from `collect_input_mouse_` and three 18-byte copy slices from the `_fmemcpy_` compiler intrinsic in [`far_memory_copy.c`](../src/runtime/far_memory_copy.c). Each copy span includes the segment-register loads, dword copy and byte tail, with no relocations. The local 10.0a split has not been audited for these newer slices, so the optional estimate keeps its previous values.

The CGA two-bit address routine reuses its first 22 compiler-generated bytes from the existing `address_cga_mono_pixel_` Watcom object. The prefix ends at an instruction boundary with no fixups; all six LE sites remain in the 87-byte assembly suffix.

The input routine now also credits the two-byte `xor esi,esi` that prepares the zero value stored in `smoothed_mouse_dx`. The exact C-generated instruction comes from the existing Watcom input context; `ESI` remains unchanged by the following delta subtraction.

The planar line renderer now supplies 74 bytes of `dispatch_device_line` from C, up from 62. The five-byte positive-X branch/load and seven-byte `movsx` load of `screen_pixel_shift` compile exactly at their linked addresses; the latter retains its LE relocation. The remaining assembly is split around these C spans, preserving exact bytes and relocations in both compiler builds and the full executable.

The profile-one movement routine now supplies C for the 17-byte close-attack range checks and branches, the seven-byte sprite-tile store and a 13-byte sidestep transform. The comparison and transform slices have no relocations; their relative branches keep the original destinations. The store's `_sprite` relocation resolves to the original address. The following two-byte `xor eax,eax` remains assembly.

The inventory-panel return now uses a ten-byte C-generated epilogue from the existing sector-activation object. Both routines save the same six registers and reserve 0x38 stack bytes; the epilogue contains no relocations.

The held-sprite routine now supplies one additional 30-byte C slice for the Z-range argument loads and call. It is compiled as an isolated helper so the previously accepted `heldspr.obj` sections and source remain unchanged. The target slice's four sprite relocations and relative call match exactly.

The `nextpage_` routine now supplies a 54-byte clock-aging slice and a 25-byte frame-state slice from C. All ten LE targets match; the clock slice also retains its two exact relative calls. Its remaining assembly spans total 1,576 bytes.

### Frame presentation

The [bundled layout](../tools/page_presentation.py) keeps 523 bytes
from earlier controls and uses four complete compilations of
[nextpage](../src/engine/nextpage.c) for the remaining 1,132 bytes.
The [earlier measurement](../tools/data/watcom-nextpage-transfer.json)
counted 119 inline bytes. [Port intrinsics](../tools/data/watcom-page-ports-transfer.json)
recovered 15 of those bytes. Compiling the two column routines, video
shutdown and page display [together](../src/engine/page_unit.c) returns
the last three frame bytes to C. The grouped object also emits the two
alignment bytes before the six-entry switch. The bundled result has
1,554 compiler instruction bytes and 101 inline bytes. The alignment
is counted separately from the routine in both profiles.

The optional Watcom 10.0a build replaces 152 instruction placements
and the table with one object from the same source. Its 372 inline
bytes include 271 reproduced by C in the bundled build. Watcom emits
the other 1,283 instruction bytes and the switch table. Both builds match exactly.

### Ray tracing

All 4,268 bytes of [hitscan](../src/engine/hitscan.c) now come from
source-built C objects in both builds. The [bundled layout](../tools/hitscan_layout.py)
preserves 3,177 earlier compiler bytes and fills the remaining 177 ranges
from three complete passes of the same function. The [transfer audit](../tools/data/watcom-hitscan-transfer.json)
measures 687 new compiler instruction bytes and 404 inline bytes. That gives
3,864 compiler-generated bytes and 404 inline bytes for the function.

Watcom 10.0a replaces all 424 placements with one object. Its 69 original
math helper invocations account for 560 inline bytes. The other 3,708
bytes are compiler instructions. The bundled build reproduces 156 bytes
of those helpers in C. Neither build links a historical engine object.

### Menu entries

The 1,532-byte renderer retains all 1,183 bytes from the previous C
placements. Six compilations of [the complete renderer](../src/fate/menu_render.c)
supply the remaining [349 instruction bytes](../tools/data/watcom-menu-render-transfer.json)
in 81 ranges. There is no inline assembly in these additions.
The [layout](../tools/menu_renderer.py) takes the entire seven-entry switch
table from one object. Compiling the renderer after its six original
neighbors reproduces the shared return into the small text routine and
two alignment bytes. This removes 379 standalone bytes in both builds.

[Menu checks](../tools/check_menu_entries.py) exercise all selected
instructions in their complete compiler passes, then verify the linked
routine against row, slider, and mutation tests.

### Textured map

The optional Watcom 10.0a build compiles [drawmapview](../src/engine/drawmapview.c)
as a whole. The complete object has 4,595 compiler bytes and 785 bytes
of original inline helpers.

The bundled build keeps all 293 earlier C placements (4,309 compiler bytes
and 36 inline bytes). Four passes over the same source supply the remaining
1,035 bytes in [151 placements](../tools/map_view_layout.py). The
[marker audit](../tools/data/watcom-drawmapview-transfer.json) attributes
558 of these bytes to the compiler and 477 to inline helpers. Together the
444 placements cover the full renderer with 4,867 compiler bytes and 513
inline bytes. Earlier C versions of helper code account for the 272 extra
compiler bytes compared with the single historical object.

### Overhead lines and sprites

The [complete historical function](../src/fate/draw_map_overlays.c)
replaces 291 bundled C placements. Both builds supply 4,158 compiler bytes
and 480 bytes of inline assembly in 41 original fixed-point helpers.
The bundled compiler preserves all 216 earlier C placements. Five passes
from the same source fill the remaining 651 bytes with 171 compiler bytes
and the 480 inline bytes. The [75 new placements](../tools/overlay_layout.py)
are recorded in the [marker audit](../tools/data/watcom-overlays-transfer.json).

### Rotated sprites

Watcom 10.0a compiles [the queue and renderer](../src/engine/rotated_sprite.c)
together. All 555 queue bytes come from C. The renderer supplies 7,318
compiler bytes and 243 inline bytes in 22 helper expansions. This removes
1,256 bytes from the historical assembly total.

The bundled [queue](../src/engine/rotatesprite.c) also compiles entirely
from C. The [marker audit](../tools/data/watcom-rotatesprite-inline-transfer.json)
records the recovery of its last 211 inline bytes.

The same paired source reproduces all 8,116 bytes under Watcom 10.5.
The bundled link keeps 6,273 earlier C bytes and replaces the remaining
1,288 standalone renderer bytes with [1,140 compiler bytes and 148
inline bytes](../tools/data/watcom-rotation-transfer.json). This gives
the bundled renderer 7,413 compiler bytes. It retains 95 bytes of C
division, interpolation and tile marking in [the scan pass](../src/engine/rotated_sprite_scan.c)
that the whole historical object supplies as inline assembly.

### Gameplay rendering

Watcom 10.0a builds [the full gameplay frame](../src/fate/render_gameplay_frame.c)
in one object at raw offsets `0x51a3d` through `0x527bc`. It emits 3,321
instruction bytes from C, 55 inline bytes in eight arithmetic calls and
80 bytes of viewport tables. The bundled build keeps the 2,619 bytes
from 23 earlier C objects. Five complete Watcom 10.5 passes supply
[702 more C bytes and the same 55 inline bytes](../tools/data/watcom-gameplay-frame-transfer.json)
across 119 placements. The compiler also emits both viewport tables. The
last 110 standalone branch bytes and 80 bytes of handwritten tables have
been removed. The [fixture](../tools/check_render_gameplay_frame.py)
checks all five passes at two addresses. The stale-player case depends
on the [original stack slot](BUILD-SOURCE-REFERENCES.md) when all scores
tie at the minimum signed integer.

### Board updates

The [3,579-byte board update](../src/fate/tagcode.c) starts at raw
offset `0x4fb6e`. The [initial transfer](../tools/data/watcom-tagcode-transfer.json)
removed the final 660 standalone bytes. The [complete function](../tools/data/watcom-tagcode-consolidation.json)
now supplies two ranges of 3,352 and 225 bytes. The moving-train code
still supplies the two-byte C negation in between. Only the test and
branch of the absolute value helper come from inline assembly.

This reduces 359 placements to three. The suite continues checking 257
displaced fragments against their original bytes and LE records. The
[environment control](../src/fate/board_environment.c) shares the complete
function's names for 51 data symbols and four calls. All 3,493 bytes
and 273 OMF fields agree after accounting for the symbol names.

### World sprite projection

The [11,175-byte renderer](../src/engine/world_sprite.c) starts at raw
offset `0x72cca`. The default build preserves 9,456 C bytes in 40 objects.
Eleven complete Watcom 10.5 builds supply the [other 1,719 bytes](../tools/data/watcom-world-sprite-transfer.json)
in 390 placements. The last 38 branches account for 209 bytes. Twenty-nine
reach the common stack release and nine branch within the renderer.
The bundled function now has 10,416 compiler-generated bytes and 759
inline bytes. It needs no standalone assembly.

The optional compiler generates 9,858 C bytes and 1,317 inline bytes in
105 helper expansions from one complete object. In the bundled build,
558 of those inline bytes come from the earlier C objects. Both builds
share the same machine code and the same six-register exit.

### Board actor initialization

The [startup routine](../src/fate/initialize_board_actors.c) at raw offset
`0x43f1a` now compiles as a single 32,303-byte function. It disables 501
actor slots and configures 115 actors. Eleven actors receive a saved
Z coordinate and 37 receive a seventh tile. Other rows retain those fields.

The [ownership record](../tools/data/watcom-board-actor-transfer.json)
preserves 31,677 C bytes and adds 626 more. This replaces 4,627 separate
C placements and 191 assembly ranges. Both builds use the complete function
without inline assembly. The earlier 69 C units still run in regression tests.

The [saved actor loader](../src/fate/restore_board_actor_sprites.c)
at `0x4bd49` uses C for the signed lotag and template lookups, height,
sector fields, interpolation mask and error-report arguments. This
replaces 110 inline bytes. The complete 698-byte function now has 693
compiler-generated bytes and five inline bytes. Three release the five
format arguments after reading the actor kind. The other two implement
Build's `copybuf` for the three coordinates.

The [loader fixture](../tools/check_restore_board_actor_sprites.py) checks
45 relocations and runs 62 scenarios on each image. It exercises the
incoming sector slot, signed indices outside the nominal tables, all
eight bits of the mode field and the stack on both error paths.

### Automap polygon clipping

The [linked polygon clipper](../src/engine/clip_automap_polygon.c) at raw
offset `0x80830` covers 3,463 bytes. The [original transfer](../tools/data/watcom-clip-polygon-transfer.json)
replaced 638 standalone bytes and ten manual DATA pointers. The
[consolidated layout](../tools/data/watcom-clip-polygon-consolidation.json)
now uses 41 spans of the ordinary function (3,118 bytes), one symbolic
jump into `ceilspritescan` (five bytes) and 44 stitching spans (340 bytes).
The stitching code preserves the compiler-generated sign tests and
negations for all four edges. The 136 inline bytes are multiply/divide
pairs and parts of Build's absolute value helpers.

This reduces 371 placements to 86. The suite checks all 214 displaced
fragments separately. The [sprite clipper](../src/engine/clippoly4.c)
has its own [behavioral fixture](../tools/check_clippoly4.py) covering
all 193 instructions, including early rejection and boundary crossings.

### Ceiling and floor spans

The two [plane scans](../src/engine/plane_scan.c) now compile together.
Watcom 10.5 emits all 1,623 bytes of `ceilscan_` and 1,658 of `florscan_`,
including the shared timer and return. Their 301 DATA references and
19 calls remain symbolic. The 10.0a research build also reproduces this
pair. The two complete functions replace 36 separately placed sections.

Of the 3,281 bytes, 2,905 are generated by C and 376 come from Build's
original inline helpers. The switch replaces 952 inline bytes with C.
Another 108 bytes previously generated by C are inside the original
`setgotpic` and `nsqrtasm` expansions. The net reduction is 844 inline bytes.
The [earlier C implementations](../experiments/probe_plane_controls.py)
remain buildable as a separate control and receive no duplicate credit.

The four fixtures run 66 cases per image. They exercise the palette,
tile cache, wall alignment, all 16 texture flag combinations for each
plane, span boundaries and early returns. Floor cases use the ceiling
epilogue from the same [verified object](../tools/plane_scan_fixture.py).

### Sector scans and wall bunches

Both compilers generate the complete [sector scan](../src/engine/sector_scan.c).
The three-byte `test cl,1` at raw offset `0x6a2dd` now belongs to Build's
copy helper. The earlier [copy setup](../src/engine/scansector_entry.c)
generated that instruction in C.

Both builds use a complete [wall renderer](../src/engine/wall_bunch.c).
The 109 inline bytes cover twelve six-byte math helpers, two buffer fills,
two buffer copies and the three-byte stack release. All 109 bytes
previously came from standalone assembly.

| Function | CODE bytes | C in both builds | Inline |
| --- | ---: | ---: | ---: |
| scansector | 1,853 | 1,745 | 108 |
| drawalls | 7,950 | 7,841 | 109 |

### Viewport and display clearing

Both builds use one function each for [clearview](../src/engine/clear_viewport.c)
and [clearallviews](../src/engine/clear_display_pages.c). Watcom emits the
32-byte switch and its nine CODE references, including the dispatch operand.
The two functions also have 44 DATA references and seven relative transfers.

| Function | Bytes | Previous C | New C | Inline | Previously unresolved |
| --- | ---: | ---: | ---: | ---: | ---: |
| clearview | 751 | 407 | 503 | 248 | 0 |
| clearallviews | 413 | 268 | 333 | 80 | 26 |

The whole functions add 161 net compiler bytes. They use Build's original
61-byte `clearbufbyte` helper five times. The earlier split implementations
expressed 29 bytes of each invocation in C. Those 145 bytes now count as
inline assembly. The [viewport](../tools/check_clearview.py) and
[page](../tools/check_clearallviews.py) tests keep both earlier C objects
as regression inputs. Each test compares 13 cases against the executable,
the split C and two placements of the new function. The earlier VGA marker
now follows the correct short jump without changing its ordinary object.

### Sprite waypoint selection

All 834 bytes of [waypoint selection](../src/fate/sprite_path_target.c)
come from Watcom C without inline assembly. The earlier 668 bytes stay in
place. The [31 new runs](../tools/sprite_path_layout.py) provide the other
166 bytes, including the three remaining DATA operands. The executable
has 13 loader pointers and 15 external transfers in this function.

| Compiler input | Earlier C | Added C | Purpose |
| --- | ---: | ---: | --- |
| `pathtarg` | 654 | 26 | Search loops and independent loads |
| `ptidx` | 14 | 0 | Waypoint and sector conversions |
| `ptrace` | 0 | 90 | Visibility branches and route lookup |
| `preload` | 0 | 8 | X arguments read after three pushes |
| `pcache` | 0 | 42 | Cache distance and final movement arguments |

The four complete compilations share a 32-byte frame and a 36-byte
argument cleanup. The cache pass uses two short waypoint indices.
The [fixture](../tools/check_sprite_path_target.py) verifies the original
placement and runs the relocated function and all four uncut compilations
against 44 cases and the original executable. It compares calls, data
and register preservation, and checks three deliberate mutations.
Reconstructing the original compilation as one object remains open.

### Vertical collision queries

Both builds compile [getzrange](../src/engine/vertical_range.c) as
one function. It replaces 286 placements. The 108 inline bytes cover
fixed-point math (90), two absolute values (12) and a stack release
before the shared return (six). Eight of those 12 absolute-value bytes
were tests and negations in the earlier C implementation.

### Patrols for both actor profiles

The [94 new placements](../tools/actor_patrol_layout.py) keep their original
compiler offsets. They cover 523 complete instructions, including 112 jumps,
seven calls and 89 DATA references. The two waypoint modes reproduce the
complete functions directly. The fixed-destination modes place the missing
bytes between earlier C spans. Mode four gets three instructions from a
second build that keeps the timer index in EAX. All register identities
have empty bodies.

The [placement checks](../tools/check_placed_code.py) compare the full control
flow, instruction boundaries and stack frames. The fixture exercises each
of the nine complete Watcom 10.5 outputs at another address, then the seven
combined functions at both addresses. All 3,105 scenarios pass. The separate
[historical control](BINARY-DEPENDENCIES.md#actor-patrol-and-movement-control)
continues to link the seven Watcom 10.0a objects directly with WLINK.

### Keyboard and mouse input

The bundled build keeps 2,336 bytes from the five existing input objects.
Three complete Watcom 10.5 builds of the [input collector](../src/fate/collect_input.c)
supply the remaining 761 bytes in [34 runs](../tools/input_collection_layout.py).
These are 218 whole instructions, including 49 jumps with their original
compiler displacements. The empty register constraints emit no instructions.
The optional Watcom 10.0a build still uses one uncut C function.

The [placement checks](../tools/check_placed_code.py) compare every selected
instruction with its corresponding block in the complete function. All
215 blocks, 146 transfers, 278 DATA references and three calls agree.
The [input test](../tools/check_collect_input.py) exercises 200 records
per build and address, checking ordered writes, FIFO reads, mouse callbacks,
brightness changes and preserved registers. Each of the three uncut
10.5 variants runs separately. The combined routine and the 10.0a
function each cover all 776 instructions at both addresses.

### Inventory panel

All 2,102 bytes of the [inventory panel](../src/fate/inventory_panel.c)
now come from Watcom C. The build retains 1,848 bytes in 145 existing
placements. Six builds of the complete routine supply another 254 bytes
in [66 runs](../tools/inventory_panel_layout.py). The register bindings
supply no instructions. The build still combines multiple compiler outputs.

The [panel checks](../tools/check_inventory_panel.py) verify all 83 data
references and compare the 88 control transfers across 106 basic blocks.
Every selected instruction has the same operation and width in the
corresponding block. All 61 newly placed jumps keep the compiler's
displacements. No reference bytes or extracted objects enter the build.

The fixture runs 51 cases on each complete compilation and on the combined
routine at two addresses. It exercises all 567 instructions of the combined
routine, including the scroll limits, group masks for combining and
splitting items, cancellation and the special stock conversion for tile 671.

### Sprite movement and obstacle avoidance

All 1,157 bytes of [movement](../src/fate/sprite_path_motion.c) now
come from Watcom C. The earlier placements retain 920 bytes. Three
more complete builds provide [54 runs](../tools/sprite_motion_layout.py)
covering 237 bytes. This replaces 228 bytes of assembly and nine C
bytes that shared two instructions with assembly. The compiler now
supplies both complete instructions and the indexed load's OMF record.

| Input | Placed bytes | Main contribution |
| --- | ---: | --- |
| `pathmove` | 880 | Movement, collision and sector updates |
| Five existing helpers | 40 | Sign extension, angle offsets and sector checks |
| `mvlimit` | 83 | Target deltas, step limits and blocked motion |
| `mvprobe` | 128 | Actor lookup, visibility probes and step counter |
| `mvturn` | 26 | Turn direction and avoidance angle |

The [fixture](../tools/check_sprite_path_motion.py) checks all 32 DATA
references, the 61-byte turn decision with all four random calls and
the instruction boundaries of every placement. It executes the relocated
routine and four uncut builds against the original in 38 cases, including
visibility values whose high words differ and signed counter wraparound.
The result still uses multiple compiler passes and placement. No inline
assembly or extracted game object contributes to the function.

### Moving a point away from walls

The historical [wall scan](../src/engine/wall_push.c) compiles the full
999-byte function in one object. Compiler instructions now cover 974 bytes,
up from 601 in the bundled build. The remaining 25 inline bytes cover one
division, two scaled products and the stack release before the jump into
the shared return. All 46 bundled placements and their C sources remain
available for Watcom 10.5.

### Collision and sliding in one object

Both compilers generate all 4,814 bytes of
[clipmove and getcliplines](../src/engine/clip_lines.c) together.
The two functions retain their original call and share a six-byte
return. They replace 355 C slices and 146 assembly placements.
The automap still uses ten bytes from the [portal test](../src/engine/getcliplines_portal.c).

| Function | Compiler instructions | Inline assembly | Standalone assembly |
| --- | ---: | ---: | ---: |
| `clipmove` | 851 | 22 | 0 |
| `getcliplines` | 3,792 | 149 | 0 |
| Total | 4,643 | 171 | 0 |

The former split build generated 4,140 compiler bytes. The 503-byte
increase accounts for 28 bytes now attributed to original helpers.
Eight are part of the fixed-point division and 20 belong to the integer
square root. Both earlier C sources remain available. Compiling the
two functions together saves a six-byte inline stack release from the
first standalone collision-line experiment. No library object contributes
to either routine.

### Earlier component snapshot

The following table records an earlier [component inventory](BINARY-DEPENDENCIES.md#component-inventory).
For current totals use the [CODE breakdown](#code-attribution). Alternative vendor and engine inputs earn no credit here.

| Assembly work | Bundled 10.5 | With local 10.0a modules |
| --- | ---: | ---: |
| Review Fate code for C restoration | 9,896 | 6,820 |
| Review Build C-origin modules for source restoration | 27,444 | 27,444 |
| Qualify historical library members | 15,538 | 15,538 |
| Identify the provider before rewriting | 17,122 | 17,122 |
| Preserve supported original assembly | 7,221 | 7,221 |
| Investigate origin | 2 | 2 |

At that snapshot the bundled build had 5,469 fewer measured inline bytes and 52,919 fewer standalone bytes than at `2195367`. The net changes include attribution updates.

Both builds use one 935-byte [numbered-board loader](../src/fate/numbered_board_loader.c) compiled by Watcom 10.5. It keeps 788 previously restored bytes and replaces 147 assembly bytes. The [slot copy](../src/fate/board_slot.c) and [tag append](../src/fate/numbered_tag_append.c) still compile as independent checks. Their 168 and 24 matching bytes are counted once inside the loader. The [loader tests](../tools/check_numbered_board.py) check all 81 DATA references, 13 calls and both angle reads after spawning a sprite.

Watcom 10.0a compiles [the input collector](../src/fate/collect_input.c) into one exact 3,097-byte object. The bundled compiler now supplies every instruction from eight C objects. Both builds have the same 278 DATA references and three calls.

The [board routing setup](../src/fate/sprite_route_dispatch.c) now compiles the cache reset, the 25-way dispatch and the waypoint scan as one continuous 1,032-byte prefix. Watcom 10.5 and 10.0a both generate those bytes and the 100-byte jump table. That retains 833 compiler bytes and replaces 199 inline bytes. The full typed version now serves as a comparison control. The matching route function supplies both ranges to the link.

The [sprite effect](../src/fate/sprite_blast.c) now matches all 532 bytes from ordinary C under Watcom 10.0a and 10.5. It retains 324 compiler bytes and replaces 208 inline bytes, including the frame setup, coordinate handling and x87 conversions. Watcom emits the three `__CHP` calls for the casts to the velocity fields. The original doubles `clipdist` at byte 18 of the sprite and leaves `xrepeat` at byte 20 unchanged. The [fixture](../tools/check_apply_sprite_blast.py) covers ten cases at three placements, including coincident coordinates and both sides of the scale clamp. It rejects both accesses when redirected to the adjacent field. The [historical link](BINARY-DEPENDENCIES.md#sprite-blast-and-x87-control) independently resolves the four float operands and all three conversion calls.

The [resolution prompt](../src/fate/prompt_video_mode.c) matches all 617 instruction bytes and its 24-byte switch table. It retains the 388 compiler bytes previously spread across 17 placements. C replaces 229 standalone instruction bytes and all six table entries. The [prompt checks](../tools/check_prompt_video_mode.py) cover 108 cases at three placements, both directly and through the compiled settings screen. The external default record stays fixed when the code and switch table move.

The [video menu](../src/fate/apply_video_mode.c), [command-line help](../src/fate/command_line_help.c) and [startup parser](../src/fate/parse_startup_arguments.c) compile together into 1,275 exact bytes. Watcom generates three six-entry tables and shares the last seven bytes of the menu with the parser. All 903 previous compiler instruction bytes remain covered. C replaces 233 standalone instruction bytes, 67 inline bytes and 72 table bytes. The adjacent [video settings help](../src/fate/prompt_video_mode.c) retains its 109 bytes in the combined [video setup object](../src/fate/video_setup.c).

The [menu replay](../tools/check_apply_video.py) exercises all 18 table slots across 94 cases. The [argument replay](../tools/check_startup_arguments.py) checks 30 cases including option order, map names, help output and register restoration. Both check original, compiled and relocated code. The tests model external calls and deliberately let the exit stub return to exercise cleanup.

The [marker audit](../tools/compare_watcom_markers.py) now verifies loops that jump between public symbols when the entire code group, public offsets, external symbols and fixups agree and the diagnostic build contains no markers. It checks instruction boundaries and external calls across the group. This identified 806 previously unmeasured compiler bytes across 45 placements in 15 objects. The code itself was unchanged.

The [palette transitions](../src/fate/palette_fade.c) and [palette update](../src/fate/update_palette_fade.c) match 335 and 574 bytes under both Watcom versions. The four transition sources now compile together. Watcom places the first 64 bytes of loop code after the dimmed test and shares its return. The loop starts at `0x366a5`. The update still exits through the existing register restore in the fade table builder. These changes preserve 782 compiler bytes and replace 127 inline bytes. The [transition tests](../tools/check_palette_fade_dispatch.py) and [update tests](../tools/check_update_palette_fade.py) cover 67 LE references, 24 transition cases and 16 update cases with two clock pairs. They exercise three placements and reject 11 mutations.

The [small text](../src/fate/draw_small_tile_text.c) and [menu text](../src/fate/draw_menu_text.c) sources now compile together. Watcom emits the shared return and all 524 bytes in one object. This preserves the earlier 410 compiler bytes and replaces 114 inline bytes. The [renderer fixture](../tools/check_menu_text.py) checks 14 LE references and exercises 19 cases at three placements. The 21 negative controls cover the fonts, DATA bindings, private renderer context and shared returns.

The [selection marker](../src/fate/draw_menu_selection_marker.c) now compiles to 242 bytes with no inline instructions, replacing 57 inline bytes. The [marker fixture](../tools/check_menu_marker.py) checks nine LE references, both renderer calls, 22 cases at three placements and four negative controls. It changes the row, viewport and animation frame between calls to check that the second marker reads them again.

The [menu frame](../src/fate/draw_menu_frame.c) matches all 298 bytes under both compilers. Watcom now generates the frame setup, entries and marker calls, replacing 60 inline bytes. Watcom releases the local highlight before the shared return in the small text renderer. The [fixture](../tools/check_menu_frame.py) checks all eight LE references, six calls and the tail jump. It runs 38 cases on the original, compiled and relocated code and rejects five mutations.

The [save-slot name editor](../src/fate/edit_save_slot_name.c) now compiles as one 370-byte function under both DOS compiler versions. This preserves 251 compiler-generated bytes and replaces 119 inline bytes. Six placements from two compilations became one, reducing the placement count by five without losing any coverage. The [fixture](../tools/check_edit_save_slot_name.py) checks 17 LE sites and 12 calls. It exercises 44 cases on the original, compiled and relocated editor and rejects seven mutations.

[Actor movement](../src/fate/actor_movement.c) matches all 326 bytes with DOS Watcom 10.5 and 10.0a. The same C file retains 244 compiler-generated bytes and replaces 82 inline bytes. Two empty register bindings keep the signed angle comparisons at 32 bits. The compiler now generates the frame, all branches and the return. The [movement fixture](../tools/check_actor_movement.py) checks 12 LE references, six calls and 72 cases, including angle wrap, a half turn and the signed distance limits. Four negative controls check the state write, range branch, stack cleanup and saved register.

The [initial actor state](../src/fate/actor_initial_state.c) supplies 2,431 DATA bytes, bringing initialized C data to 64,840 bytes. Both compiler versions produce the same object. The [board loader](../src/fate/restore_board_actor_sprites.c) and the initializer share the 29-byte sprite template. Both GAMEDATA transfers use the names and sizes of all 13 C objects. The [check](../tools/verify_actor_initial_state.py) verifies 190 incoming references, 44 symbolic operands and both transfer layouts. The movement and board code still matches 1,900 bytes and 153 LE references. No extra CODE credit comes from these changes.

Both compilers now supply all 11,274 [actor patrol](../src/fate/actor_patrol.c)
bytes from C. Watcom 10.0a emits seven complete functions. In the bundled
10.5 build the seven previous NASM files gave way to 1,999 compiler bytes,
preserving every one of the earlier 9,275 C bytes. All seven functions use
symbolic fixups for 707 DATA references and 182 calls.

The [patrol fixture](../tools/check_actor_patrol.py) checks all 2,799
instructions across 945 scenarios at each placement. It checks the
waypoint loop, inclusive and exclusive view angles, sound selection,
movement arguments, timer wrap and state changes. External calls are modeled.

The [optional 10.0a build](EXACT-BUILD.md#optional-watcom-100a-modules)
compiles [sector panning](../src/fate/sector_panning.c) into one object.
The [bundled build](../src/fate/update_sector_panning.c) also compiles all
262 instruction bytes and the 48-byte jump table. One layout supplies
all twelve case destinations, the entry, the cases and the loop back.
Three register layouts supply the sector lookup, unsigned tag guard,
clock values and switch index. Their empty register identities emit no
instructions. The [marker comparison](../tools/data/watcom-sector-panning-transfer.json)
records the removal of all 78 inline bytes. No handwritten table or
branch displacements remain.

The [nine scenarios](../tools/check_sector_panning.py) run each of the
four complete 10.5 layouts, the placed loop and the 10.0a object. They
exercise all twelve tags, including tag 23 falling through to tag 24,
out-of-range inputs, extreme clocks, zero counts and negative counts.
The placement check also verifies all 30 LE sites, including the switch
and each of the twelve CODE pointers.

The [interaction configuration](../src/fate/interaction_configuration.c) supplies 280 initialized DATA bytes under Watcom 10.0a and 10.5. The gameplay and replay functions share the configuration symbols. Replay reads two elements of a single key array. Both functions retain all 1,207 code bytes and 104 LE references. The [configuration check](../tools/verify_interaction_configuration.py) covers all 28 public offsets and 140 incoming references. Names for unused fields are provisional. This changes DATA ownership only.

The [sprite view](../src/fate/sprite_view.c) matches all 895 bytes under Watcom 10.0a and 10.5. Its C switch generates 52 tile IDs and 53 jump targets, replacing 316 bytes of NASM tables. The 579-byte routine keeps all 397 previously compiler-generated instruction bytes and adds 152 more. The two `klabs` and three `mulscale16` operations account for the remaining 30 inline bytes. Empty register constraints still guide Watcom's instruction scheduling. The [fixture](../tools/check_update_sprite_view.py) verifies all 69 LE pointers, the call to `getangle` and 73 scenarios at the original and relocated addresses.

The [terminal and inventory defaults](../src/fate/terminal_and_inventory_defaults.c) supply 3,864 initialized DATA bytes under Watcom 10.0a and 10.5. They replace the same NASM block without changing CODE coverage. The terminal scan shares the 24-byte [record definition](../src/fate/terminal.h) with the table for all 26 boards. The [board writer](../src/fate/save_board_sprites.c) now references the same animation count as the animation routines. All 56 LE references into the block and all 11 public offsets match. The meaning of the unreferenced word after the release timer remains unknown.

The [teleporter destination](../src/fate/resolve_teleport_destination.c) and [terminal scan](../src/fate/teleport_terminals.c) match all 501 and 334 bytes respectively under Watcom 10.0a and 10.5. Both compile without inline assembly or register constraints. All 588 previously compiler-generated bytes remain compiler-generated. The audit attributes 247 more bytes to C across 25 ranges. The [destination](../tools/check_resolve_teleport_destination.py) and [terminal](../tools/check_teleport_terminals.py) checks cover 24 scenarios at the original and relocated addresses, including missing wall links, signed wrap, projectile removal and the level 5 special case.

The [spawn position search](../src/fate/find_spawn_position.c) matches all 507 bytes under Watcom 10.0a and 10.5. C now handles sector selection, bounds, centroid division, the call to `pushmove` and all loop branches. The Build `mulscale16` operation accounts for six inline bytes, down from 196 inline bytes in the function. Its [nine scenarios](../tools/check_find_spawn_position.py) exercise the original, compiled and relocated bodies, including the final retry and signed integer wrap.

### Sequence start and movement

The [sequence and sprite diagnostics](../src/fate/sequence_messages.c) occupy 384 initialized DATA bytes. Ten named C arrays replace 166 bytes of standalone strings and 218 bytes of residual strings and padding. Nine CODE objects each refer to their expected messages. This change affects no CODE counts.

The [sequence starter](../src/fate/start_sequence.c) supplies all 1,017 bytes
as compiler instructions. One full Watcom 10.5 `/4r /s /or` build supplies
1,011 bytes, all 50 DATA fields and 14 calls. The same function built with
`/3r /s /ot` supplies the two movement inputs at `+0x355` in the original
order. The X coordinate is at local offset 4 after two pushes in the first
frame and at offset 0 after three pushes in the second. Both read `[ESP+12]`
and copy the signed slot from EBP. Both complete objects and all 127 fixups
are checked. The second function is 13 bytes longer, so its two private
placements avoid overwriting the adjacent advancement function.

The [sequence checks](../tools/check_sequence_start_phase.py) run both layouts
and the exact placement against the original in 30 scenarios, eight scalar
cases and 48 position cases. They check the live registers, flags, stack,
callback order and callee cleanup. They also reject 300 mutations. The
initializer, advancement and list insertion are compiled dependencies.

The [frame state machine](../src/fate/weapon_animation.c) matches as a single 1,307-byte Watcom object. It replaces 32 compiler fragments and 21 assembly fragments. The audit moved 764 bytes from standalone assembly to compiler instructions and added no inline assembly. Register constraints carry C values and contain no instructions. All internal branches come directly from the compiler.

Watcom 10.0a and 10.5 produced the same CODE and ordered FIXUPP records for this object. The [fixture](../tools/check_weapon_animation.py) exercises 855 cases on the original and at two placements of the complete object. It visits all 289 instructions and checks 119 DATA references, one external call, stack depth, registers, flags, memory effects and callback order. The callback is modeled. Gameplay smoke was skipped.

The [adjacent C tables](../src/fate/level_animation_data.c) replace 118 board script bytes and 958 animation bytes previously supplied by NASM. The state machine uses the real board 7 array symbol for the shared word at `DS:0x12868`. The fixture verifies frame zero starts at (159, 106) and checks reads before the array for negative frames. The 1,076 bytes count only toward initialized DATA.

The existing `update_mouse_held_sprite_` C object now supplies three additional compiler spans: a seven-byte `held_sprite_type` load, a seven-byte `holding_sprite` load and a seven-byte `holding_sprite` store. Their three OMF data fixups resolve to the pinned LE targets. The spans match the target instruction bytes, preserve the complete owner and callback checks, and bring this owner to 455 raw-matching C bytes across 40 data relocation sites. This moves 21 bytes from standalone assembly into compiler-generated instructions; the optional Watcom 10.0a split does not yet credit them.

The profile-one movement object now supplies four more compiler spans: a six-byte near conditional branch at `0x15ac8`, a four-byte stack store at `0x155a4`, a four-byte compare and short branch at `0x159bd`, and a four-byte stack-address load at `0x15b8b`. All four are bounded by complete matching instructions in the object and executable, carry no relocation fields, and replace their NASM slices. The profile-one C placement audit now covers 2,050 bytes across 133 LE sites. The optional Watcom 10.0a estimate does not yet credit these spans.

Text scroll cell scaling, bounds and row dispatch supply 385 exact bytes: 331 compiler bytes and 54 inline bytes for signed division and partial EDX loads. Twenty-two LE references and four clear and move call targets are verified. The bounds slices use the owning EBP frame.

[Translated newline handling](../src/runtime/txtout.c) supplies 53 compiler-generated bytes, six LE references and the scroll call.

The [text-row mover draft](../src/runtime/move_text_rows.c) adds 12 bytes of BIOS selector and offset access and five bytes of the loop guard. The [segmented fixture](../tools/check_text_rows.py) passes 36 cases covering both directions, overlap, zero counts and different row widths. It uses flat protected-mode descriptors and checks preserved segments and write bounds. Other matching spans retain their existing C owners.

The near-heap growth limit calculation now supplies 19 compiler-generated bytes from [C](../src/runtime/near_heap_growth.c), including the unsigned overflow check and saturated request. Its memory-limit relocation is bound to the original target.

The initial heap block release now matches 30 bytes from [C](../src/runtime/near_heap_growth.c): 27 compiler-generated bytes and a three-byte inline stack load. The free call retains its original target.

The contiguous heap extension now matches 27 bytes from [C](../src/runtime/near_heap_growth.c), including 16 compiler-generated bytes and 11 inline bytes for the shared stack frame and branch. The reserved EBP register remains part of the original frame.

The segment resize validation now matches 33 additional bytes from [C](../src/runtime/near_heap_growth.c). The compiler public layout is checked separately from the two overlapping credited bytes; 21 bytes of the new span remain inline guards and stack access.

Watcom's string concatenation intrinsic supplies 28 additional bytes in the scan and copy loop of `strcat_`, verified against the original. Segment setup and the two branch encodings remain in assembly.

The string-copy pair now matches 28 bytes from [C](../src/runtime/strcpy.c), including 16 compiler-generated bytes and 12 inline bytes for register saving and the original branches.

The allocation size rounding and minimum clamp now match 21 bytes from [C](../src/runtime/near_heap_allocate.c). Five bytes remain inline for the overflow branch and carry mask.

Heap split preparation and allocation marking now match 24 bytes from [C](../src/runtime/near_heap_allocate.c), including eight inline bytes for the split guard and tag operation.

The free-list scan now matches 28 bytes from [C](../src/runtime/near_heap_allocate.c): 17 compiler-generated and 11 inline bytes for the guards and carry mask.

The free-block split and relink now match 30 bytes from [C](../src/runtime/near_heap_allocate.c), including a two-byte inline jump to the allocation marker.

Whole-block unlinking now matches 21 compiler-generated bytes from [C](../src/runtime/near_heap_allocate.c), with no new inline instructions.

The allocator cursor selection now matches 20 bytes from [C](../src/runtime/near_heap_allocate.c), including 11 inline bytes for the original guards and register clear.

The free-list counter updates now match 24 compiler-generated bytes from [C](../src/runtime/near_heap_allocate.c), with no inline assembly.

Free-list insertion now matches 17 compiler-generated bytes from [C](../src/runtime/near_heap_allocate.c), with no new inline assembly.

Free-list insertion and preceding-block coalescing now match 48 bytes from [C](../src/runtime/near_heap_allocate.c), including 13 inline bytes for the exchange and branches.

The free-list scan cost estimate now contributes 14 verified bytes from [C](../src/runtime/near_heap_allocate.c). The compiler uses XOR to clear the division high word, so that instruction remains in assembly.

The free-list cursor selection and division estimate now contribute 24 verified bytes from [C](../src/runtime/near_heap_allocate.c). The compiler's XOR differs from the original SUB used to clear EDX, so the latter remains in assembly.

The free-list traversal now matches 23 compiler-generated bytes from [C](../src/runtime/near_heap_allocate.c). The three-step loop and its exit branches match without inline assembly.

Following-block coalescing now matches 31 bytes from [C](../src/runtime/near_heap_allocate.c), including four inline bytes for the saved register and return to the scan.

Released-block inspection now matches 25 bytes from [C](../src/runtime/near_heap_allocate.c), including 12 inline bytes for the tag guards.

The physical-block scan now matches 24 bytes from [C](../src/runtime/near_heap_allocate.c), including five inline bytes for the free-tag guard.

The DOS creation attribute setup adds 26 compiler-generated bytes with its mask relocation verified.

The DOS close and reopen paths reuse 30 verified bytes, including 18 inline interrupt and carry conversion bytes and 12 compiler bytes.

The DOS handle flag setup adds 18 compiler-generated bytes, including the terminal check.

DOS access mode selection adds 13 compiler-generated bytes across five verified slices.

DOS translation selection adds 14 compiler-generated bytes around the existing default-mode check.

The DOS binary and text reads reuse 20 bytes, including 12 inline interrupt and carry conversion bytes.

The DOS text read error path adds five compiler-generated bytes.

The text row selector adds 46 compiler bytes across three spans, including two verified data references.

Graphics text row selection adds 82 verified bytes, including 28 inline BIOS bytes.

The graphics mode guard adds 13 compiler bytes with its video mode reference.

The text cursor update adds 13 bytes, including six inline BIOS bytes.

Text-cell buffer selection adds 36 compiler-generated bytes with five verified data references.

General graphics clipping now reuses 240 compiler-generated bytes across fourteen verified straight-line spans. Eight data references match the pinned image. The original branches and unmatched frame code remain in assembly.

Text-row buffer selection adds 36 compiler-generated bytes with five verified data references.

Text-row address calculation adds 51 compiler-generated bytes, including two verified data references.

Text-row copy setup and stride scaling add 38 compiler-generated bytes, including one verified data reference.

Text-row copy arguments and advancement add 26 compiler-generated bytes. The loop branch remains in assembly.

The text renderer now credits 34 compiler-generated bytes for bitmap font selection and 18 for text height calculation. The font and dimension references resolve to the original LE targets. The signed division setup retains its original CDQ instruction.

The glyph position setup now matches 29 compiler-generated bytes, and centering adds 14 more. The branch and signed extension remain in the original assembly.

Graphics text rows now credit five register-save bytes and ten font selector load bytes. The C source also corrects the BIOS font argument order.

Text-mode row selection now credits 22 additional compiler-generated bytes for default rows, font services and the return and comparison sequence.

The text-row audit also credits 18 compiler bytes for register saves, row checks and returns. The graphics font register transfer adds two bytes.

The [banked graphics mode C draft](../src/runtime/set_standard_text_rows.c) passes 164 bounded comparisons of adapter probing, mode setup calls, global state and preserved registers. Six instruction spans and the six-entry generated jump table supply 507 compiler bytes with verified call, CODE and DATA references. A parameter-order sweep and signed-word prefix variants identified the matching register setup. The full compiled body still differs. The [check](../tools/check_banked_mode.py) models the device calls and checks the low-word return contract.

The [legacy font C draft](../src/runtime/set_standard_text_rows.c) passes eight bounded comparisons of BIOS calls, port writes, video memory, cursor state and preserved registers. Fifty compiler bytes match the target. The full compiled body still differs. The [check](../tools/check_other_font.py) models the segmented memory and BIOS calls.

The [counted-text C draft](../src/runtime/txtout.c) passes 56 bounded comparisons of cursor state, draw and scroll calls, BIOS arguments and preserved registers. Nine matching register-save, pointer-load and return bytes are credited. The full compiled body still differs from the target. The [check](../tools/check_text_window.py) uses the pinned object code.

The [scroll-window C draft](../src/runtime/txtscrl.c) passes 54 bounded comparisons of row-mover arguments and preserved registers. Only the nine matching register-save and restore bytes are credited. The full compiled body still differs from the target.

Run `python tools/check_scroll_window.py <reference-exe> <compiled-txtscrl-obj>` with Unicorn installed to repeat the bounded comparison.
The [VBE bank-shift calculation](../src/runtime/graphics_bank_shift.c) supplies
28 compiler-generated bytes in three spans. The original loads the divisor
between the immediate and CDQ, and branches to a shared success block.
Both writes resolve to the original bank-shift byte. The
[CPU comparison](../tools/check_graphics_bank_shift.py) checks 261 nonzero
granularities against the original calculation.
The [VBE retry draft](../src/runtime/graphics_vbe_retry.c) contributes 45 exact
bytes across five spans, including 12 inline BIOS bytes. The shared failure
and success branches remain in assembly. The
[CPU comparison](../tools/check_graphics_vbe_retry.py) checks 18 combinations
of mode numbers and modeled BIOS responses.
The [graphics mode check](../src/runtime/graphics_mode_check.c) supplies
190 matching bytes across six placements, including 72 inline BIOS bytes.
The [CPU comparison](../tools/check_graphics_mode_check.py) checks 192
combinations of requested modes and reported BIOS values. The original
conditional exits remain in the owning assembly routine.
The [mode check](../src/runtime/graphics_mode_check.c) now also matches
36 bytes of masking, register clearing and signed comparisons across six
placements. Three paths share the eight-byte signed comparison sequence.
The existing [CPU comparison](../tools/check_graphics_mode_check.py) passes
all 192 cases with the revised source.
Four further graphics BIOS calls reuse the mode-check object's 12-byte
register setup and interrupt sequence. The placements cover adapter detection
and extended-mode setup. Each contains six inline BIOS bytes and six
compiler-generated register-clearing bytes.
The [scroll-window draft](../src/runtime/txtscrl.c) now supplies the
two-byte direction register transfer and seven-byte graphics-mode test.
The latter resolves the original graphics-active byte. The
[scroll comparison](../tools/check_scroll_window.py) passes 54 bounded cases.
Four additional [graphics row-mover](../src/runtime/graphics_move_rows.c)
placements reuse 25 compiler-generated bytes that load the pixel address
and bit offset. All four data references resolve to their original targets.
The [row-mover comparison](../tools/check_graphics_move_rows.py) passes
117 graphics cases.
The [adapter override](../src/runtime/graphics_adapter_override.c) contributes
14 compiler-generated bytes for the override test and load, with both data
references verified. The [CPU comparison](../tools/check_graphics_adapter_override.py)
checks six values through the return or BIOS fallback boundary.
The [legacy graphics BIOS checks](../src/runtime/graphics_legacy_bios.c)
add 31 compiler-generated bytes for the service numbers, comparisons and
return values. The [CPU comparison](../tools/check_graphics_legacy_bios.py)
passes 16 modeled BIOS response combinations.

The binary32 packer now reuses the eight verified compiler bytes for
loading the mask and significand from the [rounding model](../src/runtime/round_single_model.c).
The two instructions have identical register inputs and no fixups. The
remaining packing operations retain their previous owners.

The [integer-packing model](../src/runtime/pack_integer_model.c) covers both
signed and unsigned extended-precision conversions, including overflow.
Its [differential fixture](../tools/check_pack_integer_model.py) compares
20,168 cases and checks register preservation and input memory. Ten bytes
of the original shared implementation now come from the compiled model.
The remaining instructions still use the assembly owner.

The [binary32 packer model](../src/runtime/pack_single_model.c) now handles
round-to-even, significand carry, exponent rebiasing, underflow and special
values in C. The [fixture](../tools/check_pack_single_model.py) compares
30,360 cases with the original and checks register and input preservation.
The exact build uses ten compiler-generated bytes for the rounding increment
and carry result. The other instructions retain their assembly ownership.

The [binary64 model](../src/runtime/pack_double_model.c) covers rounding,
normal and subnormal packing, overflow and special values. The model returns
the overflow notification code for its caller to deliver. The
[fixture](../tools/check_pack_double_model.py) compares 30,360 cases with the
original, observing the notification and skipping the external exception
handler. The exact build uses 34 compiler-generated bytes from the model.
The original variable-shift behavior at the smallest retained exponent is
preserved.

The [integer-rounding model](../src/runtime/round_integer_model.c) covers all
four rounding controls and the original halfway-bit behavior. The
[fixture](../tools/check_round_integer_model.py) checks 39,072 cases, including
every fractional-bit boundary and both signs. Two compiled stores replace
13 assembly bytes. The remaining flag-dependent instructions retain their
assembly ownership.

The [rounding word operations](../src/runtime/round_integer_ops.c) now supply
15 additional bytes for loading, clearing and incrementing the significand
words. The rounding fixture also checks 1,800 word operations and their
register contracts.

The [substring search](../src/runtime/strstr.c) now uses the Watcom `memcmp`
intrinsic with ES restored on both outcomes. The 194-byte object is unchanged.
The marker comparison attributes 11 additional bytes to compiler instructions.

The [radix formatters](../src/runtime/ltoa.c) now express digit and
output pointer updates in C. Both functions retain their exact code and
fixups. The marker comparison credits ten more compiler-generated bytes.

The [DOS path builder](../src/runtime/spawn_path.c) now uses C pointer
updates and a C drive-byte read. The marker comparison credits nine more
compiler-generated bytes while preserving the complete object.

The [hex formatter](../src/runtime/format_numeric.c) now positions its cursors
with C arithmetic after restoring ES. The marker comparison credits eleven
more compiler-generated bytes with the complete object unchanged.

The [fixed-point formatter](../src/runtime/format_numeric.c) now loads its
integer word from the C union. The marker comparison credits five more
compiler-generated bytes with the complete object unchanged.

The [radix formatters](../src/runtime/ltoa.c) now use unsigned C
remainder expressions. Both complete functions retain their exact bytes and
fixups. The marker audit credits twelve more compiler-generated bytes.

The [memory fill wrapper](../src/runtime/fill_memory.c) now expresses the byte
replication with register bindings. The marker audit credits four more
compiler-generated bytes with the complete object unchanged.

The [memory mover](../src/runtime/move_memory.c) now computes the forward and
backward copy counts and pointer updates in C. The marker audit credits 14
more compiler-generated bytes with the complete object unchanged.

The [memory move fixture](../tools/check_move_memory.py) checks 2,788 overlapping
and disjoint cases, including zero lengths and all four starting alignments.
It compares registers and flags with the original and memory with a byte-array
oracle. The emulator uses flat 32-bit segment descriptors.

The [radix formatters](../src/runtime/ltoa.c) now initialize the low
byte and return the saved output pointer through C bindings. The marker audit
credits six more compiler-generated bytes with the complete object unchanged.

## Earlier restoration notes

The [environment copy](../src/runtime/environment_copy.c) now initializes its string counter in C, removing two inline bytes. CODE and fixups remain identical.

The [environment allocation](../src/runtime/environment_copy.c) now computes the allocation size in C, removing four inline bytes. CODE and fixups remain identical.

The [environment copy](../src/runtime/environment_copy.c) now clears the vector offset in C, removing two inline bytes. CODE and fixups remain identical.

The [DOS access translation](../src/runtime/dos_access.c) now copies the error word in C, removing three inline bytes. CODE and fixups remain identical.

The [DOS access helper](../src/runtime/dos_access.c) now initializes the service register in C, removing four inline bytes. CODE and fixups remain identical.

The [DOS access helper](../src/runtime/dos_access.c) now sets the error-code high byte in C, removing two inline bytes. CODE and fixups remain identical.

The [command-line parser](../src/runtime/initialize_arguments.c) now initializes its counter and stores argument pointers in C, removing 10 inline bytes. The exact build and 499 fixtures pass.

The [DOS access error path](../src/runtime/dos_access.c) now copies its result registers in C, removing six inline bytes. The exact build and 499 fixtures pass.

The [format engine](../src/runtime/format_engine.c) now clears its flag byte in C, removing two inline bytes. The exact build and 499 fixtures pass.

Both builds produce the same 414,639-byte CODE segment. The optional
[Watcom 10.0a build](../docs/EXACT-BUILD.md#optional-watcom-100a-modules)
compiles seven [actor patrol functions](../src/fate/actor_patrol.c), the
[sector panning loop and table](../src/fate/sector_panning.c) and the entire
[input routine](../src/fate/collect_input.c) from ordinary C.
The bundled build combines C placements for these same routines.
Both profiles generate the entire sector panning loop and table.

## Presentation span lengths

The [inclusive span length functions](../src/engine/presentation_span_extent.c) supply three verified three-byte sequences in presentation and masked-column rendering. The exact build verifies both register variants.

## Rendering comparison and pixel counts

The [presentation comparison](../src/engine/presentation_byte_value.c) supplies eight bytes of signed comparison output in page presentation. The [planar span count](../src/runtime/graphics_planar_whole.c) supplies three six-byte pixel-to-byte shifts. Marker comparisons confirm all four slices are compiler-generated.

## Text palette register setup

The [text DAC setup](../src/runtime/set_video_mode.c) now uses compiler-generated register arguments for 14 bytes previously emitted by inline assembly. The BIOS interrupt remains inline. Ordinary objects and marker builds verify the transfer.

## Text palette loop

The [text attribute loop](../src/runtime/set_video_mode.c) now increments the palette index and packed attribute in C. Seven bytes moved out of inline assembly. The ordinary object and marker build confirm the original encoding and register order.

## Text initialization attribute shift

The [text initialization](../src/runtime/set_video_mode.c) now shifts the packed
attribute in C. Three bytes moved from inline assembly to compiler output.
The ordinary object and marker build confirm the exact 254-byte routine.

## Bitmap rectangle increment

The [bitmap rectangle](../src/runtime/bitmap_row_bytes.c) now increments the
last column in C. Marker comparison confirms one byte moved to compiler output
and both complete routines still match.

## Format state type

The [format conversion](../src/runtime/format_value.c) reads the type through
the shared C state pointer. The marker comparison transfers three bytes from
inline assembly while preserving the complete 1,097-byte routine.

## Hex formatter radix

The [hex formatter](../src/runtime/format_numeric.c) now sets the radix in C.
Five bytes moved from inline assembly to compiler output. Both marker builds
and the exact 97-byte routine confirm the transfer.

## Graphics cursor position

The [cursor line](../src/runtime/graphics_clip_helpers.c) now computes the
horizontal cell position in C. The marker comparison confirms three bytes
moved to compiler output with the complete routine unchanged.

## Palette service setup

The [palette writer](../src/runtime/replace_graphics_palette.c) now supplies
the DAC and EGA service numbers in C. Ten bytes moved to compiler output.
Both marker builds and the complete 213-byte routine confirm the transfer.

## Palette register copy

The [palette writer](../src/runtime/replace_graphics_palette.c) now copies the
prepared component into ECX through C bindings. The marker comparison confirms
two fewer inline bytes with the complete routine unchanged.

## Text adapter detection

The [text adapter routines](../src/runtime/set_standard_text_rows.c) now pack
the adapter codes and supply the BIOS mode number in C. Marker comparisons
confirm ten fewer inline bytes across two exact routines.

[Legacy display detection](../src/runtime/set_standard_text_rows.c) now supplies 15 additional compiler-generated bytes by passing BIOS service numbers through C.

[Display detection](../src/runtime/set_standard_text_rows.c) now uses C for BIOS arguments and packed adapter codes.

[Timer interrupt masks](../src/runtime/timer_irq_mask.c) now compute the PIC bit changes in C. Marker comparisons confirm eight fewer inline bytes across three exact routines.

[Timer command setup](../src/runtime/timer_irq_mask.c) now passes the PIT command byte in C, moving two more inline bytes to compiler output.

[Cursor color masking](../src/runtime/graphics_clip_helpers.c) now masks the low byte in C, transferring two inline bytes to compiler output.

[Cursor scanline scaling](../src/runtime/graphics_clip_helpers.c) now multiplies the row and cell height in C, transferring three inline bytes.

[Cursor scanline indexing](../src/runtime/graphics_clip_helpers.c) now increments the row in C, removing one inline byte.

[Cursor color masking](../src/runtime/graphics_clip_helpers.c) now clears the high byte in C, transferring two inline bytes to compiler output.

[Monochrome detection](../src/runtime/graphics_mono_detection.c) now clears the feature word's high byte in C, transferring two inline bytes to compiler output.

[PIT command port selection](../src/runtime/timer_irq_mask.c) now preserves the upper register bits in C, transferring four inline bytes to compiler output.

[The CGA monochrome column](../src/runtime/graphics_vga_address.c) now uses a signed C shift, transferring three inline bytes to compiler output.

[CGA bank selection](../src/runtime/graphics_vga_address.c) now adds the bank offset in C, transferring three inline bytes to compiler output.

[CGA pixel bit selection](../src/runtime/graphics_vga_address.c) now masks the coordinate in C, transferring three inline bytes to compiler output.

[VGA monochrome pixel selection](../src/runtime/graphics_vga_address.c) now masks the coordinate in C, transferring three inline bytes to compiler output.

[VGA monochrome coordinate selection](../src/runtime/graphics_vga_address.c) now clears the high byte in C, transferring two inline bytes to compiler output.

[CGA monochrome coordinate selection](../src/runtime/graphics_vga_address.c) now clears the high byte in C, transferring two inline bytes to compiler output.

[The VGA monochrome column](../src/runtime/graphics_vga_address.c) now uses a signed C shift, transferring three inline bytes to compiler output.

[The CGA row-step functions](../src/runtime/graphics_cga_up.c) now clear the bank bit in C, transferring ten inline bytes to compiler output.

[Two-plane scan entries](../src/runtime/graphics_planar_scan.c) now load their count in C, transferring four inline bytes to compiler output.

[Planar scan constants](../src/runtime/graphics_planar_constants.c) now supply five
register loads in C, transferring ten standalone assembly bytes to compiler output.
