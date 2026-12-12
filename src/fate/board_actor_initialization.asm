; Remaining register setup and epilogue of the actor initializer.
BITS 32
ORG 0x1e91a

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

section .retained_4_reg_2_input_2 align=1 vstart=0x20ca1 follows=.retained_3_direct_2
    mov ebp, 0x1b00

section .retained_bytes_20cda_idx_1 align=1 vstart=0x20cec follows=.retained_4_reg_2_input_2
    mov ecx, 0x1700

section .retained_bytes_21089_idx_1_input_2 align=1 vstart=0x21091 follows=.retained_bytes_20cda_idx_1
    mov ebp, 0x1ac0

section .retained_bytes_21211_idx_1 align=1 vstart=0x21223 follows=.retained_bytes_21089_idx_1_input_2
    mov ecx, 0x500

section .retained_9_idx_1 align=1 vstart=0x212e6 follows=.retained_bytes_21211_idx_1
    xor ebp, ebp

section .retained_9_reg_1_idx_1 align=1 vstart=0x212f4 follows=.retained_9_idx_1
    xor ecx, ecx

section .retained_9_reg_2_idx_1 align=1 vstart=0x212ff follows=.retained_9_reg_1_idx_1
    xor ebx, ebx

section .retained_9_reg_3_idx_1 align=1 vstart=0x21312 follows=.retained_9_reg_2_idx_1
    xor ch, bh

section .retained_9_8 align=1 vstart=0x2140c follows=.retained_9_reg_3_idx_1
    mov ecx, edi

section .retained_9_9_idx_1 align=1 vstart=0x21419 follows=.retained_9_8
    xor ecx, edi

section .retained_10_reg_3_input_2 align=1 vstart=0x21476 follows=.retained_9_9_idx_1
    mov ebp, 0x4700

section .retained_10_lit_1_reg_1_idx_1 align=1 vstart=0x214aa follows=.retained_10_reg_3_input_2
    mov esi, 0xfa0

section .retained_bytes_214b8 align=1 vstart=0x214b8 follows=.retained_10_lit_1_reg_1_idx_1
    xor bl, bl

section .retained_11_tiles_4_lit_2_idx_1 align=1 vstart=0x21745 follows=.retained_bytes_214b8
    xor ebp, ebp

section .retained_bytes_21758_idx_1_input_1 align=1 vstart=0x2176a follows=.retained_11_tiles_4_lit_2_idx_1
    mov esi, 0x1a65

section .retained_11_tiles_5 align=1 vstart=0x2179e follows=.retained_bytes_21758_idx_1_input_1
    mov edi, 0xa70

section .retained_bytes_21871_idx_1_input_2 align=1 vstart=0x21879 follows=.retained_11_tiles_5
    mov ebp, 0xfffff400

section .retained_12_tiles_1 align=1 vstart=0x21953 follows=.retained_bytes_21871_idx_1_input_2
    mov edi, ecx

section .retained_12_tiles_2_idx_1 align=1 vstart=0x21960 follows=.retained_12_tiles_1
    xor edi, ecx

section .retained_14_idx_1 align=1 vstart=0x21abf follows=.retained_12_tiles_2_idx_1
    xor ebp, ebp

section .retained_14_tiles_1 align=1 vstart=0x21bd8 follows=.retained_14_idx_1
    mov ecx, edi

section .retained_14_tiles_2_idx_1 align=1 vstart=0x21be5 follows=.retained_14_tiles_1
    xor ecx, edi

section .retained_15_reg_4_input_2 align=1 vstart=0x21c42 follows=.retained_14_tiles_2_idx_1
    mov ebp, 0xfffff000

section .retained_bytes_21c84_reg_1_idx_1 align=1 vstart=0x21c91 follows=.retained_15_reg_4_input_2
    mov edi, 0x4665

section .retained_15_tiles_3 align=1 vstart=0x21d28 follows=.retained_bytes_21c84_reg_1_idx_1
    mov esi, ecx

section .retained_15_tiles_4_idx_1 align=1 vstart=0x21d35 follows=.retained_15_tiles_3
    xor esi, ecx

section .retained_15_tiles_4_tiles_1_lit_2_idx_1 align=1 vstart=0x21eff follows=.retained_15_tiles_4_idx_1
    xor ebp, ebp

section .retained_bytes_21f12_idx_1 align=1 vstart=0x21f24 follows=.retained_15_tiles_4_tiles_1_lit_2_idx_1
    mov ecx, 0x765

section .retained_bytes_22017_idx_1_input_2 align=1 vstart=0x2201f follows=.retained_bytes_21f12_idx_1
    mov ebp, 0x2800

section .retained_21_reg_1_idx_1 align=1 vstart=0x22194 follows=.retained_bytes_22017_idx_1_input_2
    mov esi, 0x3e8

section .retained_bytes_221ac_idx_1 align=1 vstart=0x221af follows=.retained_21_reg_1_idx_1
    mov edi, 0x4665

section .retained_26_idx_1 align=1 vstart=0x2243d follows=.retained_bytes_221ac_idx_1
    mov ecx, 0x4665

section .retained_29_lit_1_reg_5_idx_1_input_1 align=1 vstart=0x226b0 follows=.retained_26_idx_1
    xor ebp, ebp

section .retained_29_lit_1_reg_7_idx_1 align=1 vstart=0x226c8 follows=.retained_29_lit_1_reg_5_idx_1_input_1
    mov esi, 0x3e8

section .retained_bytes_226e0_idx_1 align=1 vstart=0x226e3 follows=.retained_29_lit_1_reg_7_idx_1
    mov edi, 0x4665

section .retained_29_tiles_3 align=1 vstart=0x2277a follows=.retained_bytes_226e0_idx_1
    mov esi, ecx

section .retained_29_tiles_4_idx_1 align=1 vstart=0x22787 follows=.retained_29_tiles_3
    xor esi, ecx

section .retained_32_tiles_1 align=1 vstart=0x228cd follows=.retained_29_tiles_4_idx_1
    mov edi, ecx

section .retained_32_tiles_2_idx_1 align=1 vstart=0x228da follows=.retained_32_tiles_1
    xor edi, ecx

section .retained_34_tiles_1_lit_1_idx_1 align=1 vstart=0x22a48 follows=.retained_32_tiles_2_idx_1
    mov ebp, 0xffffdc80

section .retained_36 align=1 vstart=0x22b69 follows=.retained_34_tiles_1_lit_1_idx_1
    mov ecx, edi

section .retained_36_tiles_1_idx_1 align=1 vstart=0x22b76 follows=.retained_36
    xor ecx, edi

section .retained_38 align=1 vstart=0x22c1e follows=.retained_36_tiles_1_idx_1
    mov esi, 0x3e8

section .retained_bytes_22c30_idx_1 align=1 vstart=0x22c33 follows=.retained_38
    mov edi, 0x2e65

section .retained_38_tiles_3 align=1 vstart=0x22cdc follows=.retained_bytes_22c30_idx_1
    mov edi, ecx

section .retained_38_tiles_4_idx_1 align=1 vstart=0x22ce9 follows=.retained_38_tiles_3
    xor edi, ecx

section .retained_39 align=1 vstart=0x22e3b follows=.retained_38_tiles_4_idx_1
    mov ecx, esi

section .retained_39_tiles_1_idx_1 align=1 vstart=0x22e48 follows=.retained_39
    xor ecx, esi

section .retained_39_tiles_1_lit_4_reg_3_idx_1_input_1 align=1 vstart=0x22ed2 follows=.retained_39_tiles_1_idx_1
    xor ebp, ebp

section .retained_39_tiles_1_lit_4_reg_5_idx_1 align=1 vstart=0x22eea follows=.retained_39_tiles_1_lit_4_reg_3_idx_1_input_1
    mov esi, 0x3e8

section .retained_bytes_22f02_idx_1 align=1 vstart=0x22f05 follows=.retained_39_tiles_1_lit_4_reg_5_idx_1
    mov edi, 0x2e65

section .retained_39_tiles_4 align=1 vstart=0x22fae follows=.retained_bytes_22f02_idx_1
    mov edi, ecx

section .retained_39_tiles_5_idx_1 align=1 vstart=0x22fbb follows=.retained_39_tiles_4
    xor edi, ecx

section .retained_41 align=1 vstart=0x23113 follows=.retained_39_tiles_5_idx_1
    mov ecx, esi

section .retained_41_tiles_1_idx_1 align=1 vstart=0x23120 follows=.retained_41
    xor ecx, esi

section .retained_41_tiles_1_lit_4_reg_2_idx_1 align=1 vstart=0x231bd follows=.retained_41_tiles_1_idx_1
    mov esi, 0x3e8

section .retained_bytes_231d5_idx_1 align=1 vstart=0x231d8 follows=.retained_41_tiles_1_lit_4_reg_2_idx_1
    mov edi, 0x565

section .retained_41_tiles_4_lit_1_idx_1 align=1 vstart=0x2329f follows=.retained_bytes_231d5_idx_1
    mov ebp, 0xcb00

section .retained_43_idx_1 align=1 vstart=0x2347f follows=.retained_41_tiles_4_lit_1_idx_1
    mov ecx, 0x3665

section .retained_44_tiles_1_lit_2_reg_5_idx_1_input_1 align=1 vstart=0x236f3 follows=.retained_43_idx_1
    xor ebp, ebp

section .retained_44_tiles_1_lit_2_reg_7_idx_1 align=1 vstart=0x2370b follows=.retained_44_tiles_1_lit_2_reg_5_idx_1_input_1
    mov esi, 0x3e8

section .retained_bytes_23723_idx_1 align=1 vstart=0x23726 follows=.retained_44_tiles_1_lit_2_reg_7_idx_1
    mov edi, 0x4665

section .retained_44_tiles_4 align=1 vstart=0x237bd follows=.retained_bytes_23723_idx_1
    mov esi, ecx

section .retained_44_tiles_5_idx_1 align=1 vstart=0x237ca follows=.retained_44_tiles_4
    xor esi, ecx

section .retained_46_tiles_1 align=1 vstart=0x23910 follows=.retained_44_tiles_5_idx_1
    mov edi, ecx

section .retained_46_tiles_2_idx_1 align=1 vstart=0x2391d follows=.retained_46_tiles_1
    xor edi, ecx

section .retained_48 align=1 vstart=0x23bb1 follows=.retained_46_tiles_2_idx_1
    mov ecx, edi

section .retained_48_tiles_1_idx_1 align=1 vstart=0x23bbe follows=.retained_48
    xor ecx, edi

section .retained_50 align=1 vstart=0x23c66 follows=.retained_48_tiles_1_idx_1
    mov esi, 0x3e8

section .retained_bytes_23c78_idx_1 align=1 vstart=0x23c7b follows=.retained_50
    mov edi, 0x2e65

section .retained_50_tiles_3 align=1 vstart=0x23d24 follows=.retained_bytes_23c78_idx_1
    mov edi, ecx

section .retained_50_tiles_4_idx_1 align=1 vstart=0x23d31 follows=.retained_50_tiles_3
    xor edi, ecx

section .retained_52 align=1 vstart=0x23e83 follows=.retained_50_tiles_4_idx_1
    mov ecx, esi

section .retained_52_tiles_1_idx_1 align=1 vstart=0x23e90 follows=.retained_52
    xor ecx, esi

section .retained_53_lit_3_reg_3_idx_1_input_1 align=1 vstart=0x23f1a follows=.retained_52_tiles_1_idx_1
    xor ebp, ebp

section .retained_53_lit_3_reg_5_idx_1 align=1 vstart=0x23f32 follows=.retained_53_lit_3_reg_3_idx_1_input_1
    mov esi, 0x3e8

section .retained_bytes_23f4a_idx_1 align=1 vstart=0x23f4d follows=.retained_53_lit_3_reg_5_idx_1
    mov edi, 0x565

section .retained_60_idx_1 align=1 vstart=0x241e1 follows=.retained_bytes_23f4a_idx_1
    mov ecx, 0x1865

section .retained_60_tiles_3_lit_1_idx_1 align=1 vstart=0x242a8 follows=.retained_60_idx_1
    mov ebp, 0x8d80

section .retained_65_tiles_1 align=1 vstart=0x246a1 follows=.retained_60_tiles_3_lit_1_idx_1
    mov esi, edi

section .retained_65_tiles_2_idx_1 align=1 vstart=0x246ae follows=.retained_65_tiles_1
    xor esi, edi

section .retained_69_lit_3_idx_2_input_1 align=1 vstart=0x249ea follows=.retained_65_tiles_2_idx_1
    mov esi, ebp

section .retained_69_lit_3_reg_1_idx_1 align=1 vstart=0x249f6 follows=.retained_69_lit_3_idx_2_input_1
    xor esi, ebp

section .retained_71_tiles_3_reg_2_idx_1 align=1 vstart=0x24ada follows=.retained_69_lit_3_reg_1_idx_1
    xor ebp, ebp

section .retained_79_reg_6_idx_1 align=1 vstart=0x24eab follows=.retained_71_tiles_3_reg_2_idx_1
    mov esi, edi

section .retained_79_reg_7_idx_1 align=1 vstart=0x24eb8 follows=.retained_79_reg_6_idx_1
    xor esi, edi

section .retained_79_lit_1_idx_1 align=1 vstart=0x24ed8 follows=.retained_79_reg_7_idx_1
    mov ebp, 0xac00

section .retained_80_tiles_1 align=1 vstart=0x24ffe follows=.retained_79_lit_1_idx_1
    mov edi, ecx

section .retained_80_tiles_2_idx_1 align=1 vstart=0x2500b follows=.retained_80_tiles_1
    xor edi, ecx

section .retained_bytes_25067_idx_1_input_2 align=1 vstart=0x2506f follows=.retained_80_tiles_2_idx_1
    mov ebp, 0xffffdb80

section .retained_82 align=1 vstart=0x2515b follows=.retained_bytes_25067_idx_1_input_2
    mov ecx, esi

section .retained_82_tiles_1_idx_1 align=1 vstart=0x25168 follows=.retained_82
    xor ecx, esi

section .retained_83_lit_2_reg_2_idx_1 align=1 vstart=0x25202 follows=.retained_82_tiles_1_idx_1
    mov esi, 0x3e8

section .retained_bytes_2521a_idx_1 align=1 vstart=0x2521d follows=.retained_83_lit_2_reg_2_idx_1
    mov edi, 0x565

section .retained_85_idx_1 align=1 vstart=0x254da follows=.retained_bytes_2521a_idx_1
    mov esi, 0x3e8

section .retained_bytes_254f2_idx_1 align=1 vstart=0x254f5 follows=.retained_85_idx_1
    mov edi, 0x565

section .retained_87_tiles_4_reg_2_idx_1 align=1 vstart=0x25721 follows=.retained_bytes_254f2_idx_1
    xor ebp, ebp

section .retained_93 align=1 vstart=0x259ae follows=.retained_87_tiles_4_reg_2_idx_1
    mov ecx, esi

section .retained_93_tiles_1_idx_1 align=1 vstart=0x259bb follows=.retained_93
    xor ecx, esi

section .retained_94_lit_2_reg_2_idx_1 align=1 vstart=0x25a54 follows=.retained_93_tiles_1_idx_1
    mov esi, 0x3e8

section .retained_bytes_25a6c_idx_1 align=1 vstart=0x25a6f follows=.retained_94_lit_2_reg_2_idx_1
    mov edi, 0x1a65

section .retained_94_tiles_4_reg_2_idx_1 align=1 vstart=0x25b41 follows=.retained_bytes_25a6c_idx_1
    xor ebp, ebp

section .retained_97 align=1 vstart=0x25c13 follows=.retained_94_tiles_4_reg_2_idx_1
    xor edi, edi

section .retained_100_reg_1_idx_1 align=1 vstart=0x25d11 follows=.retained_97
    mov esi, 0x3e8

section .retained_bytes_25d29_idx_1 align=1 vstart=0x25d2c follows=.retained_100_reg_1_idx_1
    mov edi, 0x2e65

section .retained_104_idx_1 align=1 vstart=0x25fc1 follows=.retained_bytes_25d29_idx_1
    xor ebp, ebp

section .retained_111_lit_2_idx_2_input_1 align=1 vstart=0x26259 follows=.retained_104_idx_1
    mov esi, ebp

section .retained_111_lit_2_reg_1_idx_1 align=1 vstart=0x26265 follows=.retained_111_lit_2_idx_2_input_1
    xor esi, ebp

section .retained_bytes_26280_reg_1_idx_1 align=1 vstart=0x2628d follows=.retained_111_lit_2_reg_1_idx_1
    mov esi, 0x3665

section .retained_112_tiles_2 align=1 vstart=0x26322 follows=.retained_bytes_26280_reg_1_idx_1
    mov ecx, edi

section .retained_112_tiles_3_idx_1 align=1 vstart=0x2632f follows=.retained_112_tiles_2
    xor ecx, edi

section .retained_117_tiles_1 align=1 vstart=0x265b8 follows=.retained_112_tiles_3_idx_1
    mov edi, ecx

section .retained_117_tiles_2_idx_1 align=1 vstart=0x265c5 follows=.retained_117_tiles_1
    xor edi, ecx

section .retained_120_idx_1 align=1 vstart=0x26722 follows=.retained_117_tiles_2_idx_1
    xor ebp, ebp

section .retained_120_reg_3 align=1 vstart=0x26742 follows=.retained_120_idx_1
    pop ebp
    pop edi
    pop esi
    pop edx
    pop ecx
    pop ebx
    ret
