; Initialize actor slots and write the startup configuration for each board.
; Store order follows the original register allocation and preserves storage aliases.
BITS 32
ORG 0x1e91a

actor_destination_x equ 0x729fc
actor_destination_y equ 0x72a00
actor_destination_parameter_one equ 0x72a04
actor_destination_parameter_two equ 0x72a08
saved_actor_x equ 0x772c4
saved_actor_y equ 0x772c8
actor_first_waypoint equ 0x78a40
actor_z_offset equ 0x79214
actor_base_tile equ 0x7abc0
mode_one_tile equ 0x7abc2
mode_two_tile equ 0x7abc4
mode_three_tile equ 0x7abc6
mode_four_tile equ 0x7abc8
mode_five_tile equ 0x7abca
mode_six_tile equ 0x7abcc
actor_health equ 0x7cefa
saved_actor_lotag equ 0x7d6ce
actor_sequence_initial equ 0x7e4e2
actor_profile equ 0x7e8cc
actor_board equ 0x7eac1
actor_enabled equ 0x7ecb6
actor_projectile_type equ 0x7eeab
actor_mode equ 0x7f67f
first_actor_mode equ 0x7f6bd
second_actor_mode equ 0x7f6be

%macro actor_tile_index 2
    mov %1, %2
    shl %1, byte 3
    add %1, %2
%endmacro

%macro actor_destination_index 1
    movsx %1, ax
    shl %1, byte 4
%endmacro

section .text align=1
initialize_board_actors equ 0x1e91a
; Fully guarded C operations own the omitted ranges.
.disable_slot equ 0x1e926
.check_slot equ 0x1e930

section .retained_0 align=1 vstart=0x1e93b follows=.text
    mov ah, 0x5
    mov dl, 0x1

section .retained_2_direct_59 align=1 vstart=0x1eaf6 follows=.retained_0
    xor ah, ah

section .retained_2_direct_115 align=1 vstart=0x1ec21 follows=.retained_2_direct_59
    mov esi, ecx

section .retained_2_direct_124 align=1 vstart=0x1ec5e follows=.retained_2_direct_115
    xor esi, ecx

section .retained_2_direct_136 align=1 vstart=0x1ec9c follows=.retained_2_direct_124
    mov edx, ecx

section .retained_2_direct_149 align=1 vstart=0x1ecea follows=.retained_2_direct_136
    mov ebx, ecx

section .retained_2_direct_150 align=1 vstart=0x1ecf1 follows=.retained_2_direct_149
    xor ebx, edx

section .retained_2_direct_165 align=1 vstart=0x1ed3e follows=.retained_2_direct_150
    mov ebp, 0x91a5

section .retained_2_direct_169 align=1 vstart=0x1ed57 follows=.retained_2_direct_165
    mov eax, edi

section .retained_2_direct_186 align=1 vstart=0x1edbf follows=.retained_2_direct_169
    xor eax, edi
    xor ebp, ebp

section .retained_2_direct_224 align=1 vstart=0x1ee90 follows=.retained_2_direct_186
    mov eax, ecx

section .retained_2_direct_271 align=1 vstart=0x1ef7a follows=.retained_2_direct_224
    mov ebp, 0xfffff700

section .retained_2_direct_352 align=1 vstart=0x1f126 follows=.retained_2_direct_271
    mov esi, ecx

section .retained_2_direct_354 align=1 vstart=0x1f136 follows=.retained_2_direct_352
    xor esi, ecx

section .retained_2_direct_358 align=1 vstart=0x1f14d follows=.retained_2_direct_354
    mov ebp, 0x13c0

section .retained_2_direct_362 align=1 vstart=0x1f169 follows=.retained_2_direct_358
    xor eax, eax
    xor edx, edx

section .retained_2_direct_367 align=1 vstart=0x1f18a follows=.retained_2_direct_362
    xor dh, ah

section .retained_2_direct_373 align=1 vstart=0x1f1aa follows=.retained_2_direct_367
    xor ebp, ebp

section .retained_2_direct_467 align=1 vstart=0x1f3a7 follows=.retained_2_direct_373
    xor eax, eax

section .retained_2_direct_468 align=1 vstart=0x1f3ae follows=.retained_2_direct_467
    mov ebp, 0x1c00

section .retained_2_direct_480 align=1 vstart=0x1f3f0 follows=.retained_2_direct_468
    mov ebp, 0x1980

section .retained_2_direct_485 align=1 vstart=0x1f417 follows=.retained_2_direct_480
    xor ebx, ebx

section .retained_2_direct_493 align=1 vstart=0x1f449 follows=.retained_2_direct_485
    xor bh, ah

section .retained_2_direct_494 align=1 vstart=0x1f44d follows=.retained_2_direct_493
    mov ebp, 0x1d80

section .retained_2_direct_560 align=1 vstart=0x1f59c follows=.retained_2_direct_494
    mov ebp, 0x2200

section .retained_2_direct_579 align=1 vstart=0x1f60a follows=.retained_2_direct_560
    mov ebp, 0x2e80

section .retained_2_direct_663 align=1 vstart=0x1f7d5 follows=.retained_2_direct_579
    xor ebp, ebp

section .retained_2_direct_726 align=1 vstart=0x1f92b follows=.retained_2_direct_663
    mov ecx, edx

section .retained_2_direct_728 align=1 vstart=0x1f936 follows=.retained_2_direct_726
    xor ch, dh

section .retained_2_direct_754 align=1 vstart=0x1f9c0 follows=.retained_2_direct_728
    xor ebx, ebx

section .retained_2_direct_756 align=1 vstart=0x1f9c9 follows=.retained_2_direct_754
    mov ebp, 0x2c00

section .retained_2_direct_761 align=1 vstart=0x1f9e9 follows=.retained_2_direct_756
    xor bh, ah

section .retained_2_direct_771 align=1 vstart=0x1fa1e follows=.retained_2_direct_761
    mov ebp, 0xb80

section .retained_2_direct_851 align=1 vstart=0x1fbc6 follows=.retained_2_direct_771
    mov ebp, 0x1100

section .retained_2_direct_869 align=1 vstart=0x1fc1e follows=.retained_2_direct_851
    mov ebp, 0x1700

section .retained_2_direct_884 align=1 vstart=0x1fc6d follows=.retained_2_direct_869
    mov ebp, 0x1d00

section .retained_2_direct_915 align=1 vstart=0x1fd19 follows=.retained_2_direct_884
    xor ebx, ebx

section .retained_2_direct_922 align=1 vstart=0x1fd44 follows=.retained_2_direct_915
    xor bh, dh

section .retained_2_direct_952 align=1 vstart=0x1fdcd follows=.retained_2_direct_922
    mov ebp, 0x2100

section .retained_2_direct_967 align=1 vstart=0x1fe2b follows=.retained_2_direct_952
    mov ebp, 0x2e00

section .retained_2_direct_1023 align=1 vstart=0x1ff49 follows=.retained_2_direct_967
    mov ecx, edx

section .retained_2_direct_1028 align=1 vstart=0x1ff67 follows=.retained_2_direct_1023
    xor ch, dh

section .retained_2_direct_1040 align=1 vstart=0x1ffb0 follows=.retained_2_direct_1028
    xor ebx, ebx

section .retained_2_direct_1041 align=1 vstart=0x1ffb8 follows=.retained_2_direct_1040
    xor bh, dh

section .retained_2_direct_1045 align=1 vstart=0x1ffcd follows=.retained_2_direct_1041
    mov ebp, 0x2280

section .retained_2_direct_1057 align=1 vstart=0x2000d follows=.retained_2_direct_1045
    mov ebp, 0x3400

section .retained_2_direct_1072 align=1 vstart=0x2006a follows=.retained_2_direct_1057
    mov ebp, 0x2b00

section .retained_2_direct_1073 align=1 vstart=0x20074 follows=.retained_2_direct_1072
    mov ecx, eax

section .retained_2_direct_1108 align=1 vstart=0x2012f follows=.retained_2_direct_1073
    mov eax, ecx

section .retained_2_direct_1152 align=1 vstart=0x2020d follows=.retained_2_direct_1108
    mov ebp, 0x4a80

section .retained_2_direct_1168 align=1 vstart=0x20267 follows=.retained_2_direct_1152
    xor eax, eax

section .retained_2_direct_1169 align=1 vstart=0x2026e follows=.retained_2_direct_1168
    mov ebp, 0x2880

section .retained_2_direct_1184 align=1 vstart=0x202c7 follows=.retained_2_direct_1169
    mov ebp, 0x2780

section .retained_2_direct_1226 align=1 vstart=0x203a7 follows=.retained_2_direct_1184
    mov eax, edi

section .retained_2_direct_1229 align=1 vstart=0x203b8 follows=.retained_2_direct_1226
    xor eax, edi

section .retained_2_direct_1254 align=1 vstart=0x20435 follows=.retained_2_direct_1229
    mov ebp, 0x3380

section .retained_2_direct_1266 align=1 vstart=0x2047a follows=.retained_2_direct_1254
    xor eax, eax

section .retained_2_direct_1268 align=1 vstart=0x20483 follows=.retained_2_direct_1266
    mov ebp, 0x800

section .retained_2_direct_1356 align=1 vstart=0x20658 follows=.retained_2_direct_1268
    xor eax, eax

section .retained_2_direct_1357 align=1 vstart=0x2065f follows=.retained_2_direct_1356
    mov ebp, 0xffffe680

section .retained_2_direct_1373 align=1 vstart=0x206c6 follows=.retained_2_direct_1357
    mov edi, esi

section .retained_2_direct_1375 align=1 vstart=0x206d4 follows=.retained_2_direct_1373
    xor ecx, ecx

section .retained_2_direct_1378 align=1 vstart=0x206e3 follows=.retained_2_direct_1375
    xor edi, esi

section .retained_2_direct_1396 align=1 vstart=0x20747 follows=.retained_2_direct_1378
    xor cl, dl

section .retained_2_direct_1434 align=1 vstart=0x20809 follows=.retained_2_direct_1396
    xor ecx, ecx

section .retained_2_direct_1435 align=1 vstart=0x20811 follows=.retained_2_direct_1434
    xor ch, dh

section .retained_2_direct_1443 align=1 vstart=0x20834 follows=.retained_2_direct_1435
    mov ebp, 0xffffe480

section .retained_2_direct_1461 align=1 vstart=0x2089f follows=.retained_2_direct_1443
    mov ebp, 0xffffd380
    xor ebx, ebx

section .retained_2_direct_1500 align=1 vstart=0x20984 follows=.retained_2_direct_1461
    xor bh, dh

section .retained_2_direct_1535 align=1 vstart=0x20a3a follows=.retained_2_direct_1500
    mov ebp, 0xffffcc00

section .retained_2_direct_1540 align=1 vstart=0x20a57 follows=.retained_2_direct_1535
    xor eax, eax

section .retained_2_direct_1555 align=1 vstart=0x20ab0 follows=.retained_2_direct_1540
    mov ebp, 0xffffc280

section .retained_2_direct_1572 align=1 vstart=0x20b0d follows=.retained_2_direct_1555
    mov ebp, 0xffffac80

section .retained_2_direct_1605 align=1 vstart=0x20bc1 follows=.retained_2_direct_1572
    mov eax, 0x67

section .retained_2_direct_1617 align=1 vstart=0x20bfd follows=.retained_2_direct_1605
    mov ecx, 0xa70

section .retained_3_direct_2 align=1 vstart=0x20c4c follows=.retained_2_direct_1617
    xor ebx, ebx

section .retained_4_idx_1 align=1 vstart=0x20c86 follows=.retained_3_direct_2
    xor bh, bh
    mov cl, 0x5

section .retained_4_reg_2 align=1 vstart=0x20c9c follows=.retained_4_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov ebp, 0x1b00
    sub edx, ebx

section .retained_bytes_20cda align=1 vstart=0x20ce7 follows=.retained_4_reg_2
    mov bl, 0x2

section .retained_bytes_20cda_idx_1 align=1 vstart=0x20cec follows=.retained_bytes_20cda
    mov ecx, 0x1700

section .retained_bytes_20cfa align=1 vstart=0x20cfa follows=.retained_bytes_20cda_idx_1
    mov bh, 0x1

section .retained_bytes_20d04_idx_1 align=1 vstart=0x20d07 follows=.retained_bytes_20cfa
    xor cl, cl

section .retained_bytes_20d04_reg_2 align=1 vstart=0x20d1b follows=.retained_bytes_20d04_idx_1
    mov edx, ebx
    shl edx, byte 0x3
    mov esi, 0x8f8
    add edx, ebx

section .retained_bytes_20d04_reg_3 align=1 vstart=0x20d32 follows=.retained_bytes_20d04_reg_2
    mov edx, ebx
    shl edx, byte 0x3
    mov edi, 0x966
    add edx, ebx

section .retained_bytes_20e59_reg_1_idx_1 align=1 vstart=0x20e67 follows=.retained_bytes_20d04_reg_3
    mov edx, ebx
    shl edx, byte 0x3
    mov edi, 0x8f8
    add edx, ebx

section .retained_7_tail_lit_1_idx_1 align=1 vstart=0x20f63 follows=.retained_bytes_20e59_reg_1_idx_1
    mov ch, 0x10

section .retained_7_tail_lit_1_reg_1_idx_1 align=1 vstart=0x20f6f follows=.retained_7_tail_lit_1_idx_1
    mov esi, 0x3e8

section .retained_bytes_20f7d align=1 vstart=0x20f7d follows=.retained_7_tail_lit_1_reg_1_idx_1
    mov bl, 0x2

section .retained_bytes_20f7d_reg_1_idx_1 align=1 vstart=0x20f8a follows=.retained_bytes_20f7d
    mov edi, 0x1700

section .retained_bytes_20f98 align=1 vstart=0x20f98 follows=.retained_bytes_20f7d_reg_1_idx_1
    mov bh, 0x1

section .retained_bytes_20f98_reg_1_idx_1 align=1 vstart=0x20fa5 follows=.retained_bytes_20f98
    xor cl, cl

section .retained_bytes_20fca_idx_1 align=1 vstart=0x20fcd follows=.retained_bytes_20f98_reg_1_idx_1
    mov edx, ebx
    shl edx, byte 0x3
    mov ecx, 0x966
    add edx, ebx

section .retained_bytes_20fca_reg_1 align=1 vstart=0x20fe4 follows=.retained_bytes_20fca_idx_1
    mov edx, ebx
    shl edx, byte 0x3
    mov esi, 0x8f8
    add edx, ebx

section .retained_bytes_21089_idx_1 align=1 vstart=0x2108c follows=.retained_bytes_20fca_reg_1
    mov edx, ebx
    shl edx, byte 0x2
    mov ebp, 0x1ac0
    sub edx, ebx

section .retained_8_5 align=1 vstart=0x2116a follows=.retained_bytes_21089_idx_1
    mov edx, ebx

section .retained_8_6 align=1 vstart=0x2116f follows=.retained_8_5
    add edx, ebx

section .retained_8_7_reg_4_idx_1 align=1 vstart=0x211af follows=.retained_8_6
    xor bh, bh
    shl edx, byte 0x4
    mov eax, 0x6c

section .retained_8_7_reg_5_idx_1 align=1 vstart=0x211c2 follows=.retained_8_7_reg_4_idx_1
    mov cl, 0x5

section .retained_bytes_21211 align=1 vstart=0x2121e follows=.retained_8_7_reg_5_idx_1
    mov bl, 0x2

section .retained_bytes_21211_idx_1 align=1 vstart=0x21223 follows=.retained_bytes_21211
    mov ecx, 0x500

section .retained_bytes_21231 align=1 vstart=0x21231 follows=.retained_bytes_21211_idx_1
    mov bh, 0x1

section .retained_bytes_2123b_idx_1 align=1 vstart=0x2123e follows=.retained_bytes_21231
    xor cl, cl

section .retained_8_11 align=1 vstart=0x212b6 follows=.retained_bytes_2123b_idx_1
    mov edx, ebx

section .retained_8_12 align=1 vstart=0x212bb follows=.retained_8_11
    add edx, ebx

section .retained_9_idx_1 align=1 vstart=0x212e6 follows=.retained_8_12
    xor ebp, ebp

section .retained_9_reg_1_idx_1 align=1 vstart=0x212f4 follows=.retained_9_idx_1
    xor ecx, ecx

section .retained_9_reg_2_idx_1 align=1 vstart=0x212ff follows=.retained_9_reg_1_idx_1
    xor ebx, ebx
    shl edx, byte 0x4
    mov eax, 0x6d

section .retained_9_reg_3_idx_1 align=1 vstart=0x21312 follows=.retained_9_reg_2_idx_1
    xor ch, bh

section .retained_bytes_21324_idx_1 align=1 vstart=0x21327 follows=.retained_9_reg_3_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0x24c0
    sub edx, ebx

section .retained_9_6 align=1 vstart=0x21400 follows=.retained_bytes_21324_idx_1
    mov edx, ebx

section .retained_9_7 align=1 vstart=0x21405 follows=.retained_9_6
    add edx, ebx

section .retained_9_8 align=1 vstart=0x2140c follows=.retained_9_7
    mov ecx, edi

section .retained_9_9_idx_1 align=1 vstart=0x21419 follows=.retained_9_8
    xor ecx, edi

section .retained_10_idx_1 align=1 vstart=0x2144a follows=.retained_9_9_idx_1
    mov bh, 0x2
    shl edx, byte 0x4
    mov eax, 0x6e

section .retained_10_reg_1_idx_1 align=1 vstart=0x2145d follows=.retained_10_idx_1
    mov cl, 0x5

section .retained_10_reg_3 align=1 vstart=0x21471 follows=.retained_10_reg_1_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov ebp, 0x4700
    sub edx, ebx

section .retained_10_lit_1_reg_1 align=1 vstart=0x214a5 follows=.retained_10_reg_3
    mov ch, 0x10

section .retained_10_lit_1_reg_1_idx_1 align=1 vstart=0x214aa follows=.retained_10_lit_1_reg_1
    mov esi, 0xfa0

section .retained_bytes_214b8 align=1 vstart=0x214b8 follows=.retained_10_lit_1_reg_1_idx_1
    xor bl, bl

section .retained_bytes_214d3 align=1 vstart=0x214d3 follows=.retained_bytes_214b8
    mov bh, 0x1

section .retained_bytes_214dd_idx_1 align=1 vstart=0x214e0 follows=.retained_bytes_214d3
    mov cl, 0x3

section .retained_bytes_21505_idx_1 align=1 vstart=0x21508 follows=.retained_bytes_214dd_idx_1
    mov edx, ebx
    shl edx, byte 0x3
    mov ecx, 0xa70
    add edx, ebx

section .retained_11_tiles_4_lit_1_reg_3_idx_1 align=1 vstart=0x216f3 follows=.retained_bytes_21505_idx_1
    mov bh, 0x2
    shl edx, byte 0x4
    mov eax, 0x70

section .retained_11_tiles_4_lit_1_reg_4_idx_1 align=1 vstart=0x21706 follows=.retained_11_tiles_4_lit_1_reg_3_idx_1
    mov cl, 0x5

section .retained_11_tiles_4_lit_1_reg_6 align=1 vstart=0x2171a follows=.retained_11_tiles_4_lit_1_reg_4_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0x6d80
    sub edx, ebx

section .retained_11_tiles_4_lit_2_idx_1 align=1 vstart=0x21745 follows=.retained_11_tiles_4_lit_1_reg_6
    xor ebp, ebp

section .retained_bytes_21758_idx_1 align=1 vstart=0x21768 follows=.retained_11_tiles_4_lit_2_idx_1
    xor bl, bl
    mov esi, 0x1a65

section .retained_bytes_21778 align=1 vstart=0x21778 follows=.retained_bytes_21758_idx_1
    mov bh, 0x1

section .retained_bytes_21782_idx_1 align=1 vstart=0x21785 follows=.retained_bytes_21778
    mov cl, 0x3

section .retained_11_tiles_5 align=1 vstart=0x2179e follows=.retained_bytes_21782_idx_1
    mov edi, 0xa70

section .retained_bytes_21871_idx_1 align=1 vstart=0x21874 follows=.retained_11_tiles_5
    mov edx, ebx
    shl edx, byte 0x2
    mov ebp, 0xfffff400
    sub edx, ebx

section .retained_12_tiles_1 align=1 vstart=0x21953 follows=.retained_bytes_21871_idx_1
    mov edi, ecx

section .retained_12_tiles_2_idx_1 align=1 vstart=0x21960 follows=.retained_12_tiles_1
    xor edi, ecx

section .retained_13_reg_2_idx_1 align=1 vstart=0x21993 follows=.retained_12_tiles_2_idx_1
    mov bh, 0x4
    shl edx, byte 0x4
    mov eax, 0x72

section .retained_13_reg_3_idx_1 align=1 vstart=0x219a6 follows=.retained_13_reg_2_idx_1
    mov cl, 0x6

section .retained_14_idx_1 align=1 vstart=0x21abf follows=.retained_13_reg_3_idx_1
    xor ebp, ebp

section .retained_14_reg_2_idx_1 align=1 vstart=0x21ad9 follows=.retained_14_idx_1
    mov eax, 0x73

section .retained_bytes_21af8_idx_1 align=1 vstart=0x21afb follows=.retained_14_reg_2_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0xfffffb00
    sub edx, ebx

section .retained_14_tiles_1 align=1 vstart=0x21bd8 follows=.retained_bytes_21af8_idx_1
    mov ecx, edi

section .retained_14_tiles_2_idx_1 align=1 vstart=0x21be5 follows=.retained_14_tiles_1
    xor ecx, edi

section .retained_15_reg_2 align=1 vstart=0x21c1f follows=.retained_14_tiles_2_idx_1
    mov eax, 0x74
    mov bh, 0x4

section .retained_15_reg_2_idx_1 align=1 vstart=0x21c29 follows=.retained_15_reg_2
    mov cl, 0x6

section .retained_15_reg_4 align=1 vstart=0x21c3d follows=.retained_15_reg_2_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov ebp, 0xfffff000
    sub edx, ebx

section .retained_15_lit_1_reg_1 align=1 vstart=0x21c71 follows=.retained_15_reg_4
    mov ch, 0x8

section .retained_15_lit_1_reg_1_idx_1 align=1 vstart=0x21c76 follows=.retained_15_lit_1_reg_1
    mov esi, 0x3e8

section .retained_bytes_21c84 align=1 vstart=0x21c84 follows=.retained_15_lit_1_reg_1_idx_1
    mov bl, 0x1

section .retained_bytes_21c84_reg_1_idx_1 align=1 vstart=0x21c91 follows=.retained_bytes_21c84
    mov edi, 0x4665

section .retained_bytes_21c9f align=1 vstart=0x21c9f follows=.retained_bytes_21c84_reg_1_idx_1
    mov bh, 0x2

section .retained_bytes_21ca9_idx_1 align=1 vstart=0x21cac follows=.retained_bytes_21c9f
    mov cl, 0x5

section .retained_15_tiles_3 align=1 vstart=0x21d28 follows=.retained_bytes_21ca9_idx_1
    mov esi, ecx

section .retained_15_tiles_4_idx_1 align=1 vstart=0x21d35 follows=.retained_15_tiles_3
    xor esi, ecx

section .retained_15_tiles_4_lit_2 align=1 vstart=0x21d77 follows=.retained_15_tiles_4_idx_1
    mov eax, 0x75

section .retained_15_tiles_4_tiles_1_lit_1_reg_3_idx_1 align=1 vstart=0x21ead follows=.retained_15_tiles_4_lit_2
    mov bh, 0x4
    shl edx, byte 0x4
    mov eax, 0x76

section .retained_15_tiles_4_tiles_1_lit_1_reg_4_idx_1 align=1 vstart=0x21ec0 follows=.retained_15_tiles_4_tiles_1_lit_1_reg_3_idx_1
    mov cl, 0x6

section .retained_15_tiles_4_tiles_1_lit_1_reg_6 align=1 vstart=0x21ed4 follows=.retained_15_tiles_4_tiles_1_lit_1_reg_4_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0x3700
    sub edx, ebx

section .retained_15_tiles_4_tiles_1_lit_2_idx_1 align=1 vstart=0x21eff follows=.retained_15_tiles_4_tiles_1_lit_1_reg_6
    xor ebp, ebp

section .retained_bytes_21f12 align=1 vstart=0x21f1f follows=.retained_15_tiles_4_tiles_1_lit_2_idx_1
    mov bl, 0x1

section .retained_bytes_21f12_idx_1 align=1 vstart=0x21f24 follows=.retained_bytes_21f12
    mov ecx, 0x765

section .retained_bytes_21f32 align=1 vstart=0x21f32 follows=.retained_bytes_21f12_idx_1
    mov bh, 0x2

section .retained_bytes_21f3c_idx_1 align=1 vstart=0x21f3f follows=.retained_bytes_21f32
    mov cl, 0x3

section .retained_bytes_22017_idx_1 align=1 vstart=0x2201a follows=.retained_bytes_21f3c_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov ebp, 0x2800
    sub edx, ebx

section .retained_20_reg_2_idx_1 align=1 vstart=0x22137 follows=.retained_bytes_22017_idx_1
    mov bh, 0x4
    shl edx, byte 0x4
    mov eax, 0x78

section .retained_20_reg_3_idx_1 align=1 vstart=0x2214a follows=.retained_20_reg_2_idx_1
    mov cl, 0x6

section .retained_21_idx_1 align=1 vstart=0x22188 follows=.retained_20_reg_3_idx_1
    mov ch, 0x8

section .retained_21_reg_1_idx_1 align=1 vstart=0x22194 follows=.retained_21_idx_1
    mov esi, 0x3e8

section .retained_bytes_221a2 align=1 vstart=0x221a2 follows=.retained_21_reg_1_idx_1
    mov bl, 0x1

section .retained_bytes_221ac_idx_1 align=1 vstart=0x221af follows=.retained_bytes_221a2
    mov edi, 0x4665

section .retained_bytes_221bd align=1 vstart=0x221bd follows=.retained_bytes_221ac_idx_1
    mov bh, 0x2

section .retained_bytes_221c7_idx_1 align=1 vstart=0x221ca follows=.retained_bytes_221bd
    mov cl, 0x3

section .retained_22_reg_2_idx_1 align=1 vstart=0x22287 follows=.retained_bytes_221c7_idx_1
    mov eax, 0x79

section .retained_25 align=1 vstart=0x223d4 follows=.retained_22_reg_2_idx_1
    mov bh, 0x4

section .retained_25_idx_1 align=1 vstart=0x223d9 follows=.retained_25
    mov cl, 0x6

section .retained_26 align=1 vstart=0x22438 follows=.retained_25_idx_1
    mov bl, 0x1

section .retained_26_idx_1 align=1 vstart=0x2243d follows=.retained_26
    mov ecx, 0x4665

section .retained_bytes_2244b align=1 vstart=0x2244b follows=.retained_26_idx_1
    mov bh, 0x2

section .retained_bytes_22455_idx_1 align=1 vstart=0x22458 follows=.retained_bytes_2244b
    mov cl, 0x5

section .retained_27_lit_2 align=1 vstart=0x22523 follows=.retained_bytes_22455_idx_1
    mov eax, 0x7b

section .retained_29_lit_1_idx_1 align=1 vstart=0x22659 follows=.retained_27_lit_2
    mov bh, 0x4

section .retained_29_lit_1_reg_1_idx_1 align=1 vstart=0x22664 follows=.retained_29_lit_1_idx_1
    mov ecx, 0xffffff00
    shl edx, byte 0x4
    mov eax, 0x7c

section .retained_29_lit_1_reg_2_idx_1 align=1 vstart=0x2267a follows=.retained_29_lit_1_reg_1_idx_1
    mov cl, 0x6

section .retained_29_lit_1_reg_4 align=1 vstart=0x2268e follows=.retained_29_lit_1_reg_2_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0x2580
    sub edx, ebx

section .retained_29_lit_1_reg_5_idx_1 align=1 vstart=0x226ab follows=.retained_29_lit_1_reg_4
    mov edi, 0xffffcc00
    xor ebp, ebp

section .retained_29_lit_1_reg_6_idx_1 align=1 vstart=0x226bc follows=.retained_29_lit_1_reg_5_idx_1
    mov ch, 0x8

section .retained_29_lit_1_reg_7_idx_1 align=1 vstart=0x226c8 follows=.retained_29_lit_1_reg_6_idx_1
    mov esi, 0x3e8

section .retained_bytes_226d6 align=1 vstart=0x226d6 follows=.retained_29_lit_1_reg_7_idx_1
    mov bl, 0x1

section .retained_bytes_226e0_idx_1 align=1 vstart=0x226e3 follows=.retained_bytes_226d6
    mov edi, 0x4665

section .retained_bytes_226f1 align=1 vstart=0x226f1 follows=.retained_bytes_226e0_idx_1
    mov bh, 0x2

section .retained_bytes_226fb_idx_1 align=1 vstart=0x226fe follows=.retained_bytes_226f1
    mov cl, 0x4

section .retained_29_tiles_3 align=1 vstart=0x2277a follows=.retained_bytes_226fb_idx_1
    mov esi, ecx

section .retained_29_tiles_4_idx_1 align=1 vstart=0x22787 follows=.retained_29_tiles_3
    xor esi, ecx

section .retained_32_tiles_1 align=1 vstart=0x228cd follows=.retained_29_tiles_4_idx_1
    mov edi, ecx

section .retained_32_tiles_2_idx_1 align=1 vstart=0x228da follows=.retained_32_tiles_1
    xor edi, ecx

section .retained_33_lit_3 align=1 vstart=0x22920 follows=.retained_32_tiles_2_idx_1
    mov eax, 0x7e
    mov bh, 0x4

section .retained_33_lit_3_idx_1 align=1 vstart=0x2292a follows=.retained_33_lit_3
    mov cl, 0x6

section .retained_34 align=1 vstart=0x229a9 follows=.retained_33_lit_3_idx_1
    mov cl, 0x4

section .retained_34_tiles_1_lit_1_idx_1 align=1 vstart=0x22a48 follows=.retained_34
    mov ebp, 0xffffdc80

section .retained_bytes_22a87_idx_1 align=1 vstart=0x22a8a follows=.retained_34_tiles_1_lit_1_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0xffffe600
    sub edx, ebx

section .retained_36 align=1 vstart=0x22b69 follows=.retained_bytes_22a87_idx_1
    mov ecx, edi

section .retained_36_tiles_1_idx_1 align=1 vstart=0x22b76 follows=.retained_36
    xor ecx, edi

section .retained_37_lit_1_idx_1 align=1 vstart=0x22ba3 follows=.retained_36_tiles_1_idx_1
    mov esi, 0xffffec00
    shl edx, byte 0x4
    mov edi, 0xfffffb00

section .retained_37_lit_1_reg_1_idx_1 align=1 vstart=0x22bb9 follows=.retained_37_lit_1_idx_1
    mov bh, 0x5
    shl edx, byte 0x4
    mov eax, 0x80

section .retained_37_lit_1_reg_2_idx_1 align=1 vstart=0x22bcc follows=.retained_37_lit_1_reg_1_idx_1
    mov cl, 0x6

section .retained_38 align=1 vstart=0x22c1e follows=.retained_37_lit_1_reg_2_idx_1
    mov esi, 0x3e8

section .retained_bytes_22c26 align=1 vstart=0x22c26 follows=.retained_38
    mov bl, 0x3

section .retained_bytes_22c30_idx_1 align=1 vstart=0x22c33 follows=.retained_bytes_22c26
    mov edi, 0x2e65

section .retained_bytes_22c41 align=1 vstart=0x22c41 follows=.retained_bytes_22c30_idx_1
    mov bh, 0x1

section .retained_bytes_22c4b_idx_1 align=1 vstart=0x22c4e follows=.retained_bytes_22c41
    mov cl, 0x4

section .retained_38_tiles_3 align=1 vstart=0x22cdc follows=.retained_bytes_22c4b_idx_1
    mov edi, ecx

section .retained_38_tiles_4_idx_1 align=1 vstart=0x22ce9 follows=.retained_38_tiles_3
    xor edi, ecx

section .retained_38_tiles_4_lit_3 align=1 vstart=0x22d2f follows=.retained_38_tiles_4_idx_1
    mov eax, 0x81

section .retained_39 align=1 vstart=0x22e3b follows=.retained_38_tiles_4_lit_3
    mov ecx, esi

section .retained_39_tiles_1_idx_1 align=1 vstart=0x22e48 follows=.retained_39
    xor ecx, esi

section .retained_39_tiles_1_lit_4 align=1 vstart=0x22e92 follows=.retained_39_tiles_1_idx_1
    mov eax, 0x82
    mov bh, 0x5

section .retained_39_tiles_1_lit_4_idx_1 align=1 vstart=0x22e9c follows=.retained_39_tiles_1_lit_4
    mov cl, 0x6

section .retained_39_tiles_1_lit_4_reg_2 align=1 vstart=0x22eb0 follows=.retained_39_tiles_1_lit_4_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0xffffe000
    sub edx, ebx

section .retained_39_tiles_1_lit_4_reg_3_idx_1 align=1 vstart=0x22ecd follows=.retained_39_tiles_1_lit_4_reg_2
    mov edi, 0x3a00
    xor ebp, ebp

section .retained_39_tiles_1_lit_4_reg_4_idx_1 align=1 vstart=0x22ede follows=.retained_39_tiles_1_lit_4_reg_3_idx_1
    mov ch, 0x10

section .retained_39_tiles_1_lit_4_reg_5_idx_1 align=1 vstart=0x22eea follows=.retained_39_tiles_1_lit_4_reg_4_idx_1
    mov esi, 0x3e8

section .retained_bytes_22ef8 align=1 vstart=0x22ef8 follows=.retained_39_tiles_1_lit_4_reg_5_idx_1
    mov bl, 0x3

section .retained_bytes_22f02_idx_1 align=1 vstart=0x22f05 follows=.retained_bytes_22ef8
    mov edi, 0x2e65

section .retained_bytes_22f13 align=1 vstart=0x22f13 follows=.retained_bytes_22f02_idx_1
    mov bh, 0x1

section .retained_bytes_22f1d_idx_1 align=1 vstart=0x22f20 follows=.retained_bytes_22f13
    mov cl, 0x4

section .retained_39_tiles_4 align=1 vstart=0x22fae follows=.retained_bytes_22f1d_idx_1
    mov edi, ecx

section .retained_39_tiles_5_idx_1 align=1 vstart=0x22fbb follows=.retained_39_tiles_4
    xor edi, ecx

section .retained_40_lit_1_idx_1 align=1 vstart=0x22ff8 follows=.retained_39_tiles_5_idx_1
    mov edi, 0xffffff00
    shl edx, byte 0x4
    mov eax, 0x83

section .retained_41 align=1 vstart=0x23113 follows=.retained_40_lit_1_idx_1
    mov ecx, esi

section .retained_41_tiles_1_idx_1 align=1 vstart=0x23120 follows=.retained_41
    xor ecx, esi

section .retained_41_tiles_1_lit_3 align=1 vstart=0x23166 follows=.retained_41_tiles_1_idx_1
    mov eax, 0x92
    xor bh, bh

section .retained_41_tiles_1_lit_3_idx_1 align=1 vstart=0x23170 follows=.retained_41_tiles_1_lit_3
    mov cl, 0x7

section .retained_41_tiles_1_lit_4_idx_2 align=1 vstart=0x231a0 follows=.retained_41_tiles_1_lit_3_idx_1
    mov ecx, 0xcb00
    xor esi, esi

section .retained_41_tiles_1_lit_4_reg_1_idx_1 align=1 vstart=0x231b1 follows=.retained_41_tiles_1_lit_4_idx_2
    mov ch, 0x10

section .retained_41_tiles_1_lit_4_reg_2_idx_1 align=1 vstart=0x231bd follows=.retained_41_tiles_1_lit_4_reg_1_idx_1
    mov esi, 0x3e8

section .retained_bytes_231cb align=1 vstart=0x231cb follows=.retained_41_tiles_1_lit_4_reg_2_idx_1
    mov bl, 0x2

section .retained_bytes_231d5_idx_1 align=1 vstart=0x231d8 follows=.retained_bytes_231cb
    mov edi, 0x565

section .retained_bytes_231e6 align=1 vstart=0x231e6 follows=.retained_bytes_231d5_idx_1
    mov bh, 0x1

section .retained_bytes_231f0_idx_1 align=1 vstart=0x231f3 follows=.retained_bytes_231e6
    mov cl, 0x4

section .retained_41_tiles_4_lit_1_idx_1 align=1 vstart=0x2329f follows=.retained_bytes_231f0_idx_1
    mov ebp, 0xcb00

section .retained_41_tiles_4_lit_2_idx_1 align=1 vstart=0x232c0 follows=.retained_41_tiles_4_lit_1_idx_1
    mov eax, 0x93

section .retained_bytes_232e0_idx_1 align=1 vstart=0x232e3 follows=.retained_41_tiles_4_lit_2_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0xfffff400
    sub edx, ebx

section .retained_42_lit_1_idx_1 align=1 vstart=0x23408 follows=.retained_bytes_232e0_idx_1
    mov bh, 0x4
    shl edx, byte 0x4
    mov eax, 0x94

section .retained_42_lit_1_reg_1_idx_1 align=1 vstart=0x2341b follows=.retained_42_lit_1_idx_1
    mov cl, 0x7

section .retained_43 align=1 vstart=0x2347a follows=.retained_42_lit_1_reg_1_idx_1
    mov bl, 0x1

section .retained_43_idx_1 align=1 vstart=0x2347f follows=.retained_43
    mov ecx, 0x3665

section .retained_bytes_2348d align=1 vstart=0x2348d follows=.retained_43_idx_1
    mov bh, 0x2

section .retained_bytes_23497_idx_1 align=1 vstart=0x2349a follows=.retained_bytes_2348d
    mov cl, 0x4

section .retained_44_tiles_1_lit_2_idx_1 align=1 vstart=0x23694 follows=.retained_bytes_23497_idx_1
    mov ebx, 0x2680
    shl edx, byte 0x4
    mov ecx, 0xc700

section .retained_44_tiles_1_lit_2_reg_1_idx_1 align=1 vstart=0x236aa follows=.retained_44_tiles_1_lit_2_idx_1
    mov bh, 0x4
    shl edx, byte 0x4
    mov eax, 0x96

section .retained_44_tiles_1_lit_2_reg_2_idx_1 align=1 vstart=0x236bd follows=.retained_44_tiles_1_lit_2_reg_1_idx_1
    mov cl, 0x7

section .retained_44_tiles_1_lit_2_reg_4 align=1 vstart=0x236d1 follows=.retained_44_tiles_1_lit_2_reg_2_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0x2780
    sub edx, ebx

section .retained_44_tiles_1_lit_2_reg_5_idx_1 align=1 vstart=0x236ee follows=.retained_44_tiles_1_lit_2_reg_4
    mov edi, 0xad80
    xor ebp, ebp

section .retained_44_tiles_1_lit_2_reg_6_idx_1 align=1 vstart=0x236ff follows=.retained_44_tiles_1_lit_2_reg_5_idx_1
    mov ch, 0x8

section .retained_44_tiles_1_lit_2_reg_7_idx_1 align=1 vstart=0x2370b follows=.retained_44_tiles_1_lit_2_reg_6_idx_1
    mov esi, 0x3e8

section .retained_bytes_23719 align=1 vstart=0x23719 follows=.retained_44_tiles_1_lit_2_reg_7_idx_1
    mov bl, 0x1

section .retained_bytes_23723_idx_1 align=1 vstart=0x23726 follows=.retained_bytes_23719
    mov edi, 0x4665

section .retained_bytes_23734 align=1 vstart=0x23734 follows=.retained_bytes_23723_idx_1
    mov bh, 0x2

section .retained_bytes_2373e_idx_1 align=1 vstart=0x23741 follows=.retained_bytes_23734
    mov cl, 0x4

section .retained_44_tiles_4 align=1 vstart=0x237bd follows=.retained_bytes_2373e_idx_1
    mov esi, ecx

section .retained_44_tiles_5_idx_1 align=1 vstart=0x237ca follows=.retained_44_tiles_4
    xor esi, ecx

section .retained_45_lit_1_idx_1 align=1 vstart=0x23807 follows=.retained_44_tiles_5_idx_1
    mov edi, 0xa980
    shl edx, byte 0x4
    mov eax, 0x97

section .retained_46_tiles_1 align=1 vstart=0x23910 follows=.retained_45_lit_1_idx_1
    mov edi, ecx

section .retained_46_tiles_2_idx_1 align=1 vstart=0x2391d follows=.retained_46_tiles_1
    xor edi, ecx

section .retained_46_tiles_2_lit_3 align=1 vstart=0x23963 follows=.retained_46_tiles_2_idx_1
    mov eax, 0x98
    mov bh, 0x4

section .retained_46_tiles_2_lit_3_idx_1 align=1 vstart=0x2396d follows=.retained_46_tiles_2_lit_3
    mov cl, 0x7

section .retained_47 align=1 vstart=0x239ec follows=.retained_46_tiles_2_lit_3_idx_1
    mov cl, 0x4

section .retained_47_tiles_1_lit_3_idx_1 align=1 vstart=0x23aa8 follows=.retained_47
    mov ecx, 0xc100
    shl edx, byte 0x4
    mov eax, 0x99

section .retained_bytes_23acf_idx_1 align=1 vstart=0x23ad2 follows=.retained_47_tiles_1_lit_3_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0xffff9e00
    sub edx, ebx

section .retained_48 align=1 vstart=0x23bb1 follows=.retained_bytes_23acf_idx_1
    mov ecx, edi

section .retained_48_tiles_1_idx_1 align=1 vstart=0x23bbe follows=.retained_48
    xor ecx, edi

section .retained_49_idx_1 align=1 vstart=0x23beb follows=.retained_48_tiles_1_idx_1
    mov esi, 0xffffb180
    shl edx, byte 0x4
    mov edi, 0xe380

section .retained_49_reg_1_idx_1 align=1 vstart=0x23c01 follows=.retained_49_idx_1
    mov bh, 0x5
    shl edx, byte 0x4
    mov eax, 0x9a

section .retained_49_reg_2_idx_1 align=1 vstart=0x23c14 follows=.retained_49_reg_1_idx_1
    mov cl, 0x7

section .retained_50 align=1 vstart=0x23c66 follows=.retained_49_reg_2_idx_1
    mov esi, 0x3e8

section .retained_bytes_23c6e align=1 vstart=0x23c6e follows=.retained_50
    mov bl, 0x3

section .retained_bytes_23c78_idx_1 align=1 vstart=0x23c7b follows=.retained_bytes_23c6e
    mov edi, 0x2e65

section .retained_bytes_23c89 align=1 vstart=0x23c89 follows=.retained_bytes_23c78_idx_1
    mov bh, 0x1

section .retained_bytes_23c93_idx_1 align=1 vstart=0x23c96 follows=.retained_bytes_23c89
    mov cl, 0x4

section .retained_50_tiles_3 align=1 vstart=0x23d24 follows=.retained_bytes_23c93_idx_1
    mov edi, ecx

section .retained_50_tiles_4_idx_1 align=1 vstart=0x23d31 follows=.retained_50_tiles_3
    xor edi, ecx

section .retained_51_lit_2 align=1 vstart=0x23d77 follows=.retained_50_tiles_4_idx_1
    mov eax, 0x9b

section .retained_52 align=1 vstart=0x23e83 follows=.retained_51_lit_2
    mov ecx, esi

section .retained_52_tiles_1_idx_1 align=1 vstart=0x23e90 follows=.retained_52
    xor ecx, esi

section .retained_53_lit_3 align=1 vstart=0x23eda follows=.retained_52_tiles_1_idx_1
    mov eax, 0x9d
    xor bh, bh

section .retained_53_lit_3_idx_1 align=1 vstart=0x23ee4 follows=.retained_53_lit_3
    mov cl, 0x7

section .retained_53_lit_3_reg_2 align=1 vstart=0x23ef8 follows=.retained_53_lit_3_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0xffffb100
    sub edx, ebx

section .retained_53_lit_3_reg_3_idx_1 align=1 vstart=0x23f15 follows=.retained_53_lit_3_reg_2
    mov edi, 0x7500
    xor ebp, ebp

section .retained_53_lit_3_reg_4_idx_1 align=1 vstart=0x23f26 follows=.retained_53_lit_3_reg_3_idx_1
    mov ch, 0x10

section .retained_53_lit_3_reg_5_idx_1 align=1 vstart=0x23f32 follows=.retained_53_lit_3_reg_4_idx_1
    mov esi, 0x3e8

section .retained_bytes_23f40 align=1 vstart=0x23f40 follows=.retained_53_lit_3_reg_5_idx_1
    mov bl, 0x2

section .retained_bytes_23f4a_idx_1 align=1 vstart=0x23f4d follows=.retained_bytes_23f40
    mov edi, 0x565

section .retained_bytes_23f5b align=1 vstart=0x23f5b follows=.retained_bytes_23f4a_idx_1
    mov bh, 0x1

section .retained_bytes_23f65_idx_1 align=1 vstart=0x23f68 follows=.retained_bytes_23f5b
    mov cl, 0x3

section .retained_59_idx_1 align=1 vstart=0x2416d follows=.retained_bytes_23f65_idx_1
    xor bh, bh
    shl edx, byte 0x4
    mov eax, 0x9f

section .retained_59_reg_1_idx_1 align=1 vstart=0x24180 follows=.retained_59_idx_1
    mov cl, 0x7

section .retained_60 align=1 vstart=0x241dc follows=.retained_59_reg_1_idx_1
    mov bl, 0x2

section .retained_60_idx_1 align=1 vstart=0x241e1 follows=.retained_60
    mov ecx, 0x1865

section .retained_bytes_241ef align=1 vstart=0x241ef follows=.retained_60_idx_1
    mov bh, 0x1

section .retained_bytes_241f9_idx_1 align=1 vstart=0x241fc follows=.retained_bytes_241ef
    mov cl, 0x4

section .retained_60_tiles_3_lit_1_idx_1 align=1 vstart=0x242a8 follows=.retained_bytes_241f9_idx_1
    mov ebp, 0x8d80

section .retained_60_tiles_3_lit_2_idx_1 align=1 vstart=0x242c9 follows=.retained_60_tiles_3_lit_1_idx_1
    mov eax, 0xa0

section .retained_bytes_242e8_idx_1 align=1 vstart=0x242eb follows=.retained_60_tiles_3_lit_2_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0xffffea80
    sub edx, ebx

section .retained_62_idx_1 align=1 vstart=0x24414 follows=.retained_bytes_242e8_idx_1
    mov esi, 0xffffeb00
    shl edx, byte 0x4
    mov edi, 0xa100

section .retained_62_reg_1_idx_1 align=1 vstart=0x2442a follows=.retained_62_idx_1
    mov bh, 0x5
    shl edx, byte 0x4
    mov eax, 0xa1

section .retained_62_reg_2_idx_1 align=1 vstart=0x2443d follows=.retained_62_reg_1_idx_1
    mov cl, 0x7

section .retained_63 align=1 vstart=0x244b3 follows=.retained_62_reg_2_idx_1
    mov bh, 0x1

section .retained_63_idx_1 align=1 vstart=0x244b8 follows=.retained_63
    mov cl, 0x4

section .retained_64_lit_2 align=1 vstart=0x24595 follows=.retained_63_idx_1
    mov eax, 0xa2

section .retained_65_tiles_1 align=1 vstart=0x246a1 follows=.retained_64_lit_2
    mov esi, edi

section .retained_65_tiles_2_idx_1 align=1 vstart=0x246ae follows=.retained_65_tiles_1
    xor esi, edi

section .retained_66_idx_1 align=1 vstart=0x246dc follows=.retained_65_tiles_2_idx_1
    mov ebx, 0x2780
    shl edx, byte 0x4
    mov ecx, 0xa700

section .retained_66_reg_1_idx_1 align=1 vstart=0x246f2 follows=.retained_66_idx_1
    mov bh, 0x5
    shl edx, byte 0x4
    mov eax, 0xa3

section .retained_66_reg_2_idx_1 align=1 vstart=0x24705 follows=.retained_66_reg_1_idx_1
    mov cl, 0x7

section .retained_67 align=1 vstart=0x24776 follows=.retained_66_reg_2_idx_1
    mov bh, 0x1

section .retained_67_idx_1 align=1 vstart=0x2477b follows=.retained_67
    mov cl, 0x4

section .retained_68_lit_2_idx_1 align=1 vstart=0x2484f follows=.retained_67_idx_1
    mov edi, 0xad00
    shl edx, byte 0x4
    mov eax, 0xa4

section .retained_69_lit_2 align=1 vstart=0x249ab follows=.retained_68_lit_2_idx_1
    mov eax, 0xa5
    xor bh, bh

section .retained_69_lit_2_idx_1 align=1 vstart=0x249b5 follows=.retained_69_lit_2
    mov cl, 0x7

section .retained_69_lit_3_idx_2 align=1 vstart=0x249e5 follows=.retained_69_lit_2_idx_1
    mov ecx, 0xb980
    mov esi, ebp

section .retained_69_lit_3_reg_1_idx_1 align=1 vstart=0x249f6 follows=.retained_69_lit_3_idx_2
    xor esi, ebp

section .retained_71_tiles_3_reg_2_idx_1 align=1 vstart=0x24ada follows=.retained_69_lit_3_reg_1_idx_1
    xor ebp, ebp

section .retained_71_tiles_3_reg_4_idx_1 align=1 vstart=0x24af3 follows=.retained_71_tiles_3_reg_2_idx_1
    xor ecx, ecx
    shl edx, byte 0x4
    mov eax, 0xa6

section .retained_74_idx_1 align=1 vstart=0x24c50 follows=.retained_71_tiles_3_reg_4_idx_1
    xor bh, bh
    mov cl, 0xa

section .retained_76 align=1 vstart=0x24cb1 follows=.retained_74_idx_1
    mov bl, 0x2

section .retained_76_idx_1 align=1 vstart=0x24cb6 follows=.retained_76
    mov ecx, 0x565

section .retained_bytes_24cc4 align=1 vstart=0x24cc4 follows=.retained_76_idx_1
    mov bh, 0x1

section .retained_bytes_24cc4_reg_1_idx_1 align=1 vstart=0x24cd1 follows=.retained_bytes_24cc4
    mov cl, 0x4

section .retained_76_tiles_3_lit_1_idx_1 align=1 vstart=0x24d98 follows=.retained_bytes_24cc4_reg_1_idx_1
    mov eax, 0xd2

section .retained_79_idx_1 align=1 vstart=0x24e33 follows=.retained_76_tiles_3_lit_1_idx_1
    mov edx, ebx
    shl edx, byte 0x3
    mov edi, 0xa70
    add edx, ebx

section .retained_79_reg_6_idx_1 align=1 vstart=0x24eab follows=.retained_79_idx_1
    mov esi, edi

section .retained_79_reg_7_idx_1 align=1 vstart=0x24eb8 follows=.retained_79_reg_6_idx_1
    xor esi, edi

section .retained_79_lit_1_idx_1 align=1 vstart=0x24ed8 follows=.retained_79_reg_7_idx_1
    mov ebp, 0xac00

section .retained_79_lit_2_reg_1 align=1 vstart=0x24eff follows=.retained_79_lit_1_idx_1
    mov eax, 0xd3
    mov bh, 0x4

section .retained_79_lit_2_reg_1_idx_1 align=1 vstart=0x24f09 follows=.retained_79_lit_2_reg_1
    mov cl, 0xa

section .retained_80 align=1 vstart=0x24f7f follows=.retained_79_lit_2_reg_1_idx_1
    mov bh, 0x2

section .retained_80_idx_1 align=1 vstart=0x24f84 follows=.retained_80
    mov cl, 0x4

section .retained_80_tiles_1 align=1 vstart=0x24ffe follows=.retained_80_idx_1
    mov edi, ecx

section .retained_80_tiles_2_idx_1 align=1 vstart=0x2500b follows=.retained_80_tiles_1
    xor edi, ecx

section .retained_81_idx_1 align=1 vstart=0x25040 follows=.retained_80_tiles_2_idx_1
    mov edi, 0x9d00
    shl edx, byte 0x4
    mov eax, 0xd4

section .retained_bytes_25067_idx_1 align=1 vstart=0x2506a follows=.retained_81_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov ebp, 0xffffdb80
    sub edx, ebx

section .retained_82 align=1 vstart=0x2515b follows=.retained_bytes_25067_idx_1
    mov ecx, esi

section .retained_82_tiles_1_idx_1 align=1 vstart=0x25168 follows=.retained_82
    xor ecx, esi

section .retained_83_lit_1_idx_1 align=1 vstart=0x251a2 follows=.retained_82_tiles_1_idx_1
    xor bh, bh
    shl edx, byte 0x4
    mov eax, 0xb1

section .retained_83_lit_1_reg_1_idx_1 align=1 vstart=0x251b5 follows=.retained_83_lit_1_idx_1
    mov cl, 0x18

section .retained_83_lit_2_idx_2 align=1 vstart=0x251e5 follows=.retained_83_lit_1_reg_1_idx_1
    mov ecx, 0x1f80
    xor esi, esi

section .retained_83_lit_2_reg_1_idx_1 align=1 vstart=0x251f6 follows=.retained_83_lit_2_idx_2
    mov ch, 0x10

section .retained_83_lit_2_reg_2_idx_1 align=1 vstart=0x25202 follows=.retained_83_lit_2_reg_1_idx_1
    mov esi, 0x3e8

section .retained_bytes_25210 align=1 vstart=0x25210 follows=.retained_83_lit_2_reg_2_idx_1
    mov bl, 0x2

section .retained_bytes_2521a_idx_1 align=1 vstart=0x2521d follows=.retained_bytes_25210
    mov edi, 0x565

section .retained_bytes_2522b align=1 vstart=0x2522b follows=.retained_bytes_2521a_idx_1
    mov bh, 0x1

section .retained_bytes_25235_idx_1 align=1 vstart=0x25238 follows=.retained_bytes_2522b
    mov cl, 0x5

section .retained_83_tiles_3_lit_1_reg_1_idx_1 align=1 vstart=0x25310 follows=.retained_bytes_25235_idx_1
    mov ecx, 0xffffea00
    shl edx, byte 0x4
    mov eax, 0xb2

section .retained_bytes_25338_idx_1 align=1 vstart=0x2533b follows=.retained_83_tiles_3_lit_1_reg_1_idx_1
    mov edx, ebx
    shl edx, byte 0x2
    mov esi, 0xffffa080
    sub edx, ebx

section .retained_84_tiles_3_reg_3_idx_1 align=1 vstart=0x2546c follows=.retained_bytes_25338_idx_1
    mov edi, 0x2100

section .retained_84_tiles_3_reg_4_idx_1 align=1 vstart=0x2547a follows=.retained_84_tiles_3_reg_3_idx_1
    xor bh, bh
    shl edx, byte 0x4
    mov eax, 0xb3

section .retained_84_tiles_3_reg_5_idx_1 align=1 vstart=0x2548d follows=.retained_84_tiles_3_reg_4_idx_1
    mov cl, 0x18

section .retained_85 align=1 vstart=0x254d5 follows=.retained_84_tiles_3_reg_5_idx_1
    mov ch, 0x10

section .retained_85_idx_1 align=1 vstart=0x254da follows=.retained_85
    mov esi, 0x3e8

section .retained_bytes_254e8 align=1 vstart=0x254e8 follows=.retained_85_idx_1
    mov bl, 0x2

section .retained_bytes_254f2_idx_1 align=1 vstart=0x254f5 follows=.retained_bytes_254e8
    mov edi, 0x565

section .retained_bytes_25503 align=1 vstart=0x25503 follows=.retained_bytes_254f2_idx_1
    mov bh, 0x1

section .retained_bytes_2550d_idx_1 align=1 vstart=0x25510 follows=.retained_bytes_25503
    mov cl, 0x3

section .retained_87_tiles_4_reg_2_idx_1 align=1 vstart=0x25721 follows=.retained_bytes_2550d_idx_1
    xor ebp, ebp

section .retained_87_tiles_4_reg_4_idx_1 align=1 vstart=0x2573d follows=.retained_87_tiles_4_reg_2_idx_1
    mov eax, 0xb5

section .retained_87_tiles_4_reg_5_idx_1 align=1 vstart=0x2574b follows=.retained_87_tiles_4_reg_4_idx_1
    xor bh, bh
    mov cl, 0x18

section .retained_93 align=1 vstart=0x259ae follows=.retained_87_tiles_4_reg_5_idx_1
    mov ecx, esi

section .retained_93_tiles_1_idx_1 align=1 vstart=0x259bb follows=.retained_93
    xor ecx, esi

section .retained_94_lit_1 align=1 vstart=0x259fd follows=.retained_93_tiles_1_idx_1
    mov eax, 0xb7
    mov bh, 0x2

section .retained_94_lit_1_idx_1 align=1 vstart=0x25a07 follows=.retained_94_lit_1
    mov cl, 0x18

section .retained_94_lit_2_idx_2 align=1 vstart=0x25a37 follows=.retained_94_lit_1_idx_1
    mov ecx, 0x400
    xor esi, esi

section .retained_94_lit_2_reg_1_idx_1 align=1 vstart=0x25a48 follows=.retained_94_lit_2_idx_2
    mov ch, 0x10

section .retained_94_lit_2_reg_2_idx_1 align=1 vstart=0x25a54 follows=.retained_94_lit_2_reg_1_idx_1
    mov esi, 0x3e8

section .retained_bytes_25a62 align=1 vstart=0x25a62 follows=.retained_94_lit_2_reg_2_idx_1
    xor bl, bl

section .retained_bytes_25a6c_idx_1 align=1 vstart=0x25a6f follows=.retained_bytes_25a62
    mov edi, 0x1a65

section .retained_bytes_25a7d align=1 vstart=0x25a7d follows=.retained_bytes_25a6c_idx_1
    mov bh, 0x1

section .retained_bytes_25a87_idx_1 align=1 vstart=0x25a8a follows=.retained_bytes_25a7d
    mov cl, 0x2

section .retained_94_tiles_2 align=1 vstart=0x25ab7 follows=.retained_bytes_25a87_idx_1
    xor ecx, ecx

section .retained_94_tiles_4_reg_2_idx_1 align=1 vstart=0x25b41 follows=.retained_94_tiles_2
    xor ebp, ebp

section .retained_94_tiles_4_reg_5 align=1 vstart=0x25b63 follows=.retained_94_tiles_4_reg_2_idx_1
    mov eax, 0xb8

section .retained_97 align=1 vstart=0x25c13 follows=.retained_94_tiles_4_reg_5
    xor edi, edi

section .retained_99 align=1 vstart=0x25cc1 follows=.retained_97
    mov bh, 0x5

section .retained_99_idx_1 align=1 vstart=0x25cc6 follows=.retained_99
    mov cl, 0x18

section .retained_100_idx_1 align=1 vstart=0x25d05 follows=.retained_99_idx_1
    mov ch, 0x10

section .retained_100_reg_1_idx_1 align=1 vstart=0x25d11 follows=.retained_100_idx_1
    mov esi, 0x3e8

section .retained_bytes_25d1f align=1 vstart=0x25d1f follows=.retained_100_reg_1_idx_1
    mov bl, 0x3

section .retained_bytes_25d29_idx_1 align=1 vstart=0x25d2c follows=.retained_bytes_25d1f
    mov edi, 0x2e65

section .retained_bytes_25d3a align=1 vstart=0x25d3a follows=.retained_bytes_25d29_idx_1
    mov bh, 0x1

section .retained_bytes_25d44_idx_1 align=1 vstart=0x25d47 follows=.retained_bytes_25d3a
    mov cl, 0x4

section .retained_100_tiles_2 align=1 vstart=0x25d74 follows=.retained_bytes_25d44_idx_1
    xor ecx, ecx

section .retained_101_lit_1 align=1 vstart=0x25e22 follows=.retained_100_tiles_2
    mov eax, 0xba

section .retained_102 align=1 vstart=0x25ed5 follows=.retained_101_lit_1
    xor edi, edi

section .retained_103_reg_1_idx_1 align=1 vstart=0x25f6f follows=.retained_102
    mov bh, 0x5
    shl edx, byte 0x4
    mov eax, 0xbb

section .retained_103_reg_2_idx_1 align=1 vstart=0x25f82 follows=.retained_103_reg_1_idx_1
    mov cl, 0x18

section .retained_104_idx_1 align=1 vstart=0x25fc1 follows=.retained_103_reg_2_idx_1
    xor ebp, ebp

section .retained_106_tiles_2 align=1 vstart=0x26028 follows=.retained_104_idx_1
    xor ecx, ecx

section .retained_111_lit_1 align=1 vstart=0x2621a follows=.retained_106_tiles_2
    mov eax, 0xbd
    mov bh, 0x4

section .retained_111_lit_1_idx_1 align=1 vstart=0x26224 follows=.retained_111_lit_1
    mov cl, 0x18

section .retained_111_lit_2_idx_2 align=1 vstart=0x26254 follows=.retained_111_lit_1_idx_1
    mov ecx, 0xc00
    mov esi, ebp

section .retained_111_lit_2_reg_1_idx_1 align=1 vstart=0x26265 follows=.retained_111_lit_2_idx_2
    xor esi, ebp

section .retained_112 align=1 vstart=0x26278 follows=.retained_111_lit_2_reg_1_idx_1
    mov ecx, 0x3e8

section .retained_bytes_26280 align=1 vstart=0x26280 follows=.retained_112
    mov bl, 0x1

section .retained_bytes_26280_reg_1_idx_1 align=1 vstart=0x2628d follows=.retained_bytes_26280
    mov esi, 0x3665

section .retained_bytes_2629b align=1 vstart=0x2629b follows=.retained_bytes_26280_reg_1_idx_1
    mov bh, 0x2

section .retained_bytes_262a5_idx_1 align=1 vstart=0x262a8 follows=.retained_bytes_2629b
    mov cl, 0x4

section .retained_112_tiles_2 align=1 vstart=0x26322 follows=.retained_bytes_262a5_idx_1
    mov ecx, edi

section .retained_112_tiles_3_idx_1 align=1 vstart=0x2632f follows=.retained_112_tiles_2
    xor ecx, edi

section .retained_113_lit_1_reg_1_idx_1 align=1 vstart=0x26369 follows=.retained_112_tiles_3_idx_1
    mov ecx, 0xfffffb00
    shl edx, byte 0x4
    mov eax, 0xbe

section .retained_115_reg_3_idx_1 align=1 vstart=0x264b0 follows=.retained_113_lit_1_reg_1_idx_1
    mov bh, 0x4
    shl edx, byte 0x4
    mov eax, 0xbf

section .retained_115_reg_4_idx_1 align=1 vstart=0x264c3 follows=.retained_115_reg_3_idx_1
    mov cl, 0x18

section .retained_117 align=1 vstart=0x26539 follows=.retained_115_reg_4_idx_1
    mov bh, 0x2

section .retained_117_idx_1 align=1 vstart=0x2653e follows=.retained_117
    mov cl, 0x1

section .retained_117_tiles_1 align=1 vstart=0x265b8 follows=.retained_117_idx_1
    mov edi, ecx

section .retained_117_tiles_2_idx_1 align=1 vstart=0x265c5 follows=.retained_117_tiles_1
    xor edi, ecx

section .retained_118_reg_2_idx_1 align=1 vstart=0x265fb follows=.retained_117_tiles_2_idx_1
    mov eax, 0xc0

section .retained_120_idx_1 align=1 vstart=0x26722 follows=.retained_118_reg_2_idx_1
    xor ebp, ebp

section .retained_120_reg_3 align=1 vstart=0x26742 follows=.retained_120_idx_1
    pop ebp
    pop edi
    pop esi
    pop edx
    pop ecx
    pop ebx
    ret
