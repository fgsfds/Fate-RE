; Trace a direction for tagged walls, sectors, and sprites.
BITS 32

sintable equ 0x2300a0
clipsectorlist equ 0x195f50
sector equ 0x27c3a0
wall equ 0x2310a0
headspritesect equ 0x28891e
sprite equ 0x2040a0
tilesizy equ 0x1f4020
picanm equ 0x1ed3a0
tilesizx equ 0x1f2020
nextspritesect equ 0x1f9ca0
lintersect equ 0x5261d

; The remaining instructions retain their original virtual addresses.
neartag_process_sector equ 0x5209c
neartag_process_wall equ 0x520e5
neartag_branch_185 equ 0x52146
neartag_branch_1b1 equ 0x52172
neartag_branch_1cd equ 0x5218e
neartag_branch_1e9 equ 0x521aa
neartag_branch_1fd equ 0x521be
neartag_branch_293 equ 0x52254
neartag_branch_2ab equ 0x5226c
neartag_branch_31c equ 0x522dd
neartag_find_queued_sector equ 0x522f0
neartag_branch_339 equ 0x522fa
neartag_branch_33e equ 0x522ff
neartag_advance_wall equ 0x5231d
neartag_test_wall equ 0x52329
neartag_process_sprite equ 0x5234a
neartag_branch_3b7 equ 0x52378
neartag_test_sprite_tags equ 0x52394
neartag_branch_47a equ 0x5243b
neartag_branch_4b1 equ 0x52472
neartag_branch_574 equ 0x52535
neartag_branch_582 equ 0x52543
neartag_branch_591 equ 0x52552
neartag_branch_59f equ 0x52560
neartag_advance_sprite equ 0x525e0
neartag_test_sprite equ 0x525ec
neartag_restore_stack equ 0x52612

section .neartag_51fc1 align=1 vstart=0x51fc1 follows=.text
    push esi
    push edi
    push ebp
    sub esp, 0x5c

section .neartag_52002 align=1 vstart=0x52002 follows=.neartag_51fc1
    jl near neartag_restore_stack

section .neartag_52014 align=1 vstart=0x52014 follows=.neartag_52002
    jl near neartag_restore_stack

section .neartag_5201d align=1 vstart=0x5201d follows=.neartag_52014
    jg near neartag_restore_stack

section .neartag_5203e align=1 vstart=0x5203e follows=.neartag_5201d
    imul ebx
    shrd eax, edx, 0xe

section .neartag_52066 align=1 vstart=0x52066 follows=.neartag_5203e
    imul ebx
    shrd eax, edx, 0xe

section .neartag_520e0 align=1 vstart=0x520e0 follows=.neartag_52066
    jmp near neartag_test_wall

section .neartag_52116 align=1 vstart=0x52116 follows=.neartag_520e0
    jl short neartag_branch_1b1

section .neartag_52126 align=1 vstart=0x52126 follows=.neartag_52116
    je short neartag_branch_185

section .neartag_5213d align=1 vstart=0x5213d follows=.neartag_52126
    je short neartag_branch_185

section .neartag_52154 align=1 vstart=0x52154 follows=.neartag_5213d
    je short neartag_branch_1b1

section .neartag_5216b align=1 vstart=0x5216b follows=.neartag_52154
    je short neartag_branch_1b1

section .neartag_52180 align=1 vstart=0x52180 follows=.neartag_5216b
    je short neartag_branch_1cd

section .neartag_52187 align=1 vstart=0x52187 follows=.neartag_52180
    je short neartag_branch_1cd

section .neartag_5219c align=1 vstart=0x5219c follows=.neartag_52187
    je short neartag_branch_1e9

section .neartag_521a3 align=1 vstart=0x521a3 follows=.neartag_5219c
    je short neartag_branch_1e9

section .neartag_521b0 align=1 vstart=0x521b0 follows=.neartag_521a3
    jne short neartag_branch_1fd

section .neartag_521b8 align=1 vstart=0x521b8 follows=.neartag_521b0
    jl near neartag_advance_wall

section .neartag_521ea align=1 vstart=0x521ea follows=.neartag_521b8
    jl near neartag_advance_wall

section .neartag_5222b align=1 vstart=0x5222b follows=.neartag_521ea
    jne near neartag_advance_wall

section .neartag_52238 align=1 vstart=0x52238 follows=.neartag_5222b
    je near neartag_branch_31c

section .neartag_52247 align=1 vstart=0x52247 follows=.neartag_52238
    je short neartag_branch_293

section .neartag_5225f align=1 vstart=0x5225f follows=.neartag_52247
    je short neartag_branch_2ab

section .neartag_522b1 align=1 vstart=0x522b1 follows=.neartag_5225f
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0xe

section .neartag_522e3 align=1 vstart=0x522e3 follows=.neartag_522b1
    jl short neartag_advance_wall

section .neartag_522ee align=1 vstart=0x522ee follows=.neartag_522e3
    jmp short neartag_branch_339

section .neartag_522f8 align=1 vstart=0x522f8 follows=.neartag_522ee
    je short neartag_branch_33e

section .neartag_522fd align=1 vstart=0x522fd follows=.neartag_522f8
    jge short neartag_find_queued_sector

section .neartag_52301 align=1 vstart=0x52301 follows=.neartag_522fd
    jge short neartag_advance_wall

section .neartag_52332 align=1 vstart=0x52332 follows=.neartag_52301
    jge near neartag_process_wall

section .neartag_52345 align=1 vstart=0x52345 follows=.neartag_52332
    jmp near neartag_test_sprite

section .neartag_52368 align=1 vstart=0x52368 follows=.neartag_52345
    je short neartag_branch_3b7

section .neartag_5236f align=1 vstart=0x5236f follows=.neartag_52368
    je short neartag_branch_3b7

section .neartag_52386 align=1 vstart=0x52386 follows=.neartag_5236f
    je short neartag_test_sprite_tags

section .neartag_5238d align=1 vstart=0x5238d follows=.neartag_52386
    je short neartag_test_sprite_tags

section .neartag_5239a align=1 vstart=0x5239a follows=.neartag_5238d
    je near neartag_advance_sprite

section .neartag_523db align=1 vstart=0x523db follows=.neartag_5239a
    jle near neartag_advance_sprite

section .neartag_523ef align=1 vstart=0x523ef follows=.neartag_523db
    je near neartag_advance_sprite

section .neartag_523fd align=1 vstart=0x523fd follows=.neartag_523ef
    imul ebx
    idiv ecx

section .neartag_5242c align=1 vstart=0x5242c follows=.neartag_523fd
    je short neartag_branch_47a

section .neartag_52442 align=1 vstart=0x52442 follows=.neartag_5242c
    test byte [edx + picanm+2], 0xff
    je short neartag_branch_4b1
    mov edx, dword [edx + picanm]

section .neartag_5247b align=1 vstart=0x5247b follows=.neartag_52442
    jg near neartag_advance_sprite

section .neartag_5248d align=1 vstart=0x5248d follows=.neartag_5247b
    jg near neartag_advance_sprite

section .neartag_524bd align=1 vstart=0x524bd follows=.neartag_5248d
    imul ebx
    idiv ecx

section .neartag_524c9 align=1 vstart=0x524c9 follows=.neartag_524bd
    imul ebx
    idiv ecx

section .neartag_524f5 align=1 vstart=0x524f5 follows=.neartag_524c9
    jg near neartag_advance_sprite

section .neartag_52501 align=1 vstart=0x52501 follows=.neartag_524f5
    imul ebx
    idiv ecx

section .neartag_52513 align=1 vstart=0x52513 follows=.neartag_52501
    imul ebx
    idiv ecx

section .neartag_52531 align=1 vstart=0x52531 follows=.neartag_52513
    jns short neartag_branch_574

section .neartag_5253f align=1 vstart=0x5253f follows=.neartag_52531
    jns short neartag_branch_582

section .neartag_5254e align=1 vstart=0x5254e follows=.neartag_5253f
    jns short neartag_branch_591

section .neartag_5255c align=1 vstart=0x5255c follows=.neartag_5254e
    jns short neartag_branch_59f

section .neartag_52564 align=1 vstart=0x52564 follows=.neartag_5255c
    jge short neartag_advance_sprite

section .neartag_525b4 align=1 vstart=0x525b4 follows=.neartag_52564
    imul ebx
    xchg esi, eax
    mov ebx, edx
    imul edi
    add eax, esi
    adc edx, ebx
    shrd eax, edx, 0xe

section .neartag_525f6 align=1 vstart=0x525f6 follows=.neartag_525b4
    jge near neartag_process_sprite

section .neartag_5260c align=1 vstart=0x5260c follows=.neartag_525f6
    jl near neartag_process_sector

section .neartag_52614 align=1 vstart=0x52614 follows=.neartag_5260c
    add esp, 0x5c
    pop ebp
    pop edi
    pop esi
    ret 0x1c
