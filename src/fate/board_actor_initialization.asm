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
    mov ebx, 0xffffea00
    mov edi, 0x3e8
    xor ecx, ecx
    xor esi, esi

section .retained_1 align=1 vstart=0x1e959 follows=.retained_0
    mov [0x772d4], ebx
    mov [actor_z_offset + 1*4], ecx
    mov [mode_one_tile + 1*18], si
    mov [mode_five_tile + 1*18], si
    mov [mode_six_tile + 1*18], si
    mov [actor_first_waypoint + 1*4], si
    mov [actor_health + 2*2], di
    mov edx, 0xffffc400
    mov bl, 0x3
    mov cl, 0x2
    mov ah, 0x10
    xor esi, esi
    xor edi, edi
    mov [0x772d0], edx
    mov [actor_projectile_type + 1], bl
    mov [actor_mode + 1], cl

section .retained_2 align=1 vstart=0x1e9c1 follows=.retained_1
    mov [actor_z_offset + 2*4], esi
    mov [actor_sequence_initial + 2], ah
    mov [actor_destination_x + 2*16], esi
    mov [actor_destination_y + 2*16], edi
    mov [actor_destination_parameter_one + 2*16], esi
    mov dh, 0x10
    mov ebx, 0x2e65
    mov ecx, 0xa02
    mov eax, 0x1a65
    mov esi, 0x1a65
    mov edi, 0xa70
    mov [actor_sequence_initial + 1], dh
    mov [saved_actor_lotag + 1*2], bx
    mov [actor_base_tile + 1*18], cx
    mov [mode_two_tile + 1*18], cx
    mov [mode_three_tile + 1*18], cx
    mov [mode_four_tile + 1*18], cx
    mov [saved_actor_lotag + 2*2], ax
    mov [saved_actor_lotag + 3*2], si
    mov [actor_base_tile + 3*18], di
    mov [mode_two_tile + 3*18], di
    mov [mode_three_tile + 3*18], di
    mov [mode_four_tile + 3*18], di
    mov edx, 0x3e8
    mov bh, 0x1
    mov ch, 0x2
    xor eax, eax
    xor esi, esi
    mov [actor_health + 1*2], dx
    mov [actor_profile + 1], bh
    mov [actor_enabled + 2], ch
    mov [actor_board + 2], bh
    mov [actor_mode + 2], ch
    mov [actor_destination_parameter_two + 2*16], eax
    mov [actor_enabled + 3], ch
    mov [actor_z_offset + 3*4], eax
    mov [mode_five_tile + 3*18], si
    mov edx, 0xffffda00
    mov ebx, 0xffffe900
    mov cl, 0x1
    xor al, al
    mov [0x772dc], edx
    mov [0x772e0], ebx
    mov [actor_board + 3], cl
    mov [actor_projectile_type + 3], al
    mov ch, 0x10
    mov ah, 0x1
    xor dl, dl
    xor ebx, ebx
    mov [actor_projectile_type + 2], dl
    mov [mode_one_tile + 2*18], bx
    mov [mode_five_tile + 2*18], bx
    mov [mode_six_tile + 2*18], bx
    mov [actor_first_waypoint + 2*4], bx
    mov [actor_sequence_initial + 3], ch
    mov [actor_profile + 3], ah
    mov dh, 0x1
    mov ebx, 0x6a00
    mov ecx, 0x3e8
    xor ah, ah
    mov [actor_profile + 2], dh
    mov edx, 0xa70
    mov [0x772ec], ebx
    mov [actor_base_tile + 2*18], dx
    mov [mode_two_tile + 2*18], dx
    mov [mode_three_tile + 2*18], dx
    mov [mode_four_tile + 2*18], dx
    mov edx, 0x300
    mov [actor_health + 3*2], cx
    mov [0x772e8], edx
    mov dl, 0x2
    mov [mode_one_tile + 3*18], ax
    mov [actor_mode + 3], dl
    mov bl, 0x1
    mov edi, 0x8f8
    mov [mode_six_tile + 3*18], si
    mov [actor_first_waypoint + 3*4], ax
    mov [actor_health + 4*2], cx
    mov [actor_enabled + 5], al
    xor dh, dh
    mov cl, 0x2
    mov eax, 0x565
    mov [actor_enabled + 4], dh
    mov [actor_board + 4], bl
    mov [mode_two_tile + 4*18], di
    mov [mode_three_tile + 4*18], di
    mov [mode_four_tile + 4*18], di
    xor esi, esi
    mov edx, 0xffffbf00
    mov ebx, 0x200
    mov edi, 0x3e8
    mov [actor_destination_x + 3*16], esi
    mov [actor_destination_y + 3*16], esi
    mov [actor_destination_parameter_one + 3*16], esi
    mov [actor_destination_parameter_two + 3*16], esi
    mov [actor_z_offset + 4*4], esi
    mov [actor_projectile_type + 4], cl
    mov [saved_actor_lotag + 5*2], ax
    mov ch, 0x1
    mov al, 0x2
    mov [0x772f4], edx
    mov [0x772f8], ebx
    mov [actor_health + 5*2], di
    mov [actor_health + 21*2], di
    mov bh, 0x10
    mov dl, 0x1
    mov [actor_profile + 4], ch
    mov [actor_mode + 4], cl
    mov [actor_board + 21], al
    mov ecx, 0x966
    mov ah, 0x10
    mov [actor_sequence_initial + 4], bh
    mov [actor_board + 5], dl
    mov ebx, 0x565
    mov edx, 0xffffe200
    mov [actor_base_tile + 4*18], cx
    mov esi, ecx
    mov [mode_one_tile + 4*18], cx
    mov [mode_five_tile + 4*18], cx
    mov [mode_six_tile + 4*18], cx
    mov [actor_base_tile + 5*18], cx
    mov [mode_one_tile + 5*18], cx
    mov [actor_sequence_initial + 21], ah
    mov [actor_projectile_type + 21], al
    mov [saved_actor_lotag + 4*2], bx
    mov [0x77300], edx
    xor esi, ecx
    mov ebx, 0xffffff00
    mov dh, 0x10
    mov [actor_first_waypoint + 4*4], si
    mov [0x77304], ebx
    mov [actor_sequence_initial + 5], dh
    xor esi, esi
    mov bl, 0x2
    mov [actor_destination_x + 4*16], esi
    mov [actor_destination_y + 4*16], esi
    mov [actor_destination_parameter_one + 4*16], esi
    mov [actor_destination_parameter_two + 4*16], esi
    mov [actor_z_offset + 5*4], esi
    mov edx, ecx
    mov [actor_destination_x + 5*16], esi
    mov [actor_destination_y + 5*16], esi
    mov [actor_destination_parameter_one + 5*16], esi
    mov [actor_destination_parameter_two + 5*16], esi
    mov [actor_z_offset + 21*4], esi
    mov esi, 0x565
    mov [actor_projectile_type + 5], bl
    mov [mode_five_tile + 5*18], dx
    mov [mode_six_tile + 5*18], dx
    mov bh, 0x1
    mov [saved_actor_lotag + 21*2], si
    mov [actor_profile + 5], bh
    mov [actor_mode + 5], bl
    mov ebx, ecx
    mov ecx, 0x8f8
    xor ebx, edx
    mov edx, 0x100
    mov [mode_two_tile + 5*18], cx
    mov [mode_three_tile + 5*18], cx
    mov [mode_four_tile + 5*18], cx
    mov [actor_first_waypoint + 5*4], bx
    mov ebx, 0x5600
    mov [0x773c0], edx
    xor ch, ch
    mov dh, 0x1
    mov [actor_enabled + 21], ch
    mov [0x773c4], ebx
    mov [actor_profile + 21], dh
    mov edi, 0x966
    mov bh, 0x4
    mov cl, 0x3
    mov ebp, 0x91a5
    mov [actor_mode + 21], dh
    xor esi, esi
    mov edx, 0x8f8
    mov [actor_base_tile + 21*18], di
    mov eax, edi
    mov [mode_one_tile + 21*18], di
    mov [mode_five_tile + 21*18], di
    mov [mode_six_tile + 21*18], di
    mov [actor_destination_x + 21*16], esi
    mov [actor_destination_y + 21*16], esi
    mov [actor_destination_parameter_one + 21*16], esi
    mov [actor_destination_parameter_two + 21*16], esi
    mov [actor_enabled + 41], bh
    mov [actor_board + 41], cl
    mov [actor_z_offset + 41*4], esi
    mov [actor_destination_parameter_one + 41*16], ebp
    mov ebx, 0x92a0
    mov ch, 0x8
    mov esi, 0x6c5a
    mov [mode_two_tile + 21*18], dx
    mov [mode_three_tile + 21*18], dx
    mov [mode_four_tile + 21*18], dx
    xor eax, edi
    xor ebp, ebp
    mov edx, 0x6c5a
    mov edi, 0x92a0
    mov [actor_first_waypoint + 21*4], ax
    mov [0x774b4], ebx
    mov [actor_sequence_initial + 41], ch
    mov [actor_destination_x + 41*16], esi
    mov [actor_destination_parameter_one + 42*16], ebp
    mov al, 0x1
    mov ebx, 0x765
    mov ecx, 0x9b8
    mov esi, 0x3e8
    mov [0x774b0], edx
    mov [actor_destination_y + 41*16], edi
    mov [actor_destination_parameter_two + 41*16], edi
    mov edx, 0x3e8
    mov edi, 0x865
    mov [actor_projectile_type + 41], al
    mov [saved_actor_lotag + 41*2], bx
    mov [actor_base_tile + 41*18], cx
    mov [mode_one_tile + 41*18], cx
    mov [mode_two_tile + 41*18], cx
    mov [mode_three_tile + 41*18], cx
    mov [mode_four_tile + 41*18], cx
    mov [mode_five_tile + 41*18], cx
    mov [actor_health + 42*2], si
    mov ah, 0x2
    mov bl, 0x3
    mov [actor_health + 41*2], dx
    mov [saved_actor_lotag + 42*2], di
    xor esi, esi
    mov dl, 0x5
    mov [actor_profile + 41], ah
    mov [actor_board + 42], bl
    mov [actor_destination_x + 42*16], esi
    mov [actor_destination_parameter_two + 42*16], esi
    xor edi, edi
    mov ebx, 0x7a00
    mov [actor_mode + 41], dl
    mov eax, ecx
    mov [actor_destination_y + 42*16], edi
    mov dh, 0x4
    mov [0x774c0], ebx
    mov [actor_base_tile + 42*18], ax
    mov [mode_one_tile + 42*18], ax
    mov [mode_two_tile + 42*18], ax
    mov [mode_three_tile + 42*18], ax
    mov [mode_four_tile + 42*18], ax
    mov [mode_five_tile + 42*18], ax
    xor ecx, ecx
    mov bh, 0x5
    mov [actor_first_waypoint + 41*4], cx
    mov [actor_enabled + 42], dh
    xor eax, eax
    mov edx, 0x9400
    mov [actor_sequence_initial + 42], bh
    mov [actor_first_waypoint + 42*4], ax
    xor ecx, ecx
    mov ah, 0x4
    mov ebx, 0x7a00
    mov [0x774bc], edx
    mov [actor_z_offset + 42*4], ecx
    mov cl, 0x1
    mov dl, 0x3
    mov [actor_enabled + 43], ah
    mov [0x774cc], ebx
    mov [actor_projectile_type + 42], cl
    mov [actor_board + 43], dl
    mov ch, 0x2
    mov edx, 0x6de8
    mov [actor_profile + 42], ch
    mov [actor_mode + 42], ch
    mov [0x774c8], edx
    mov dh, 0x5
    mov ebx, 0x965
    mov [actor_z_offset + 43*4], esi
    mov [actor_projectile_type + 43], cl
    mov [actor_profile + 43], ch
    mov [actor_mode + 43], ch
    mov [actor_destination_x + 43*16], esi
    mov [actor_destination_y + 43*16], edi
    mov [actor_destination_parameter_one + 43*16], ebp
    mov [actor_z_offset + 61*4], esi
    xor eax, eax
    mov ecx, 0x9b8
    mov esi, 0x3e8
    mov edi, 0x1165
    mov ebp, 0xfffff700
    mov [actor_sequence_initial + 43], dh
    mov [saved_actor_lotag + 43*2], bx
    mov [actor_destination_parameter_two + 43*16], eax
    mov edx, 0x3e8
    mov al, 0x4
    mov ebx, 0xfffff700
    mov [actor_base_tile + 43*18], cx
    mov [mode_one_tile + 43*18], cx
    mov [mode_two_tile + 43*18], cx
    mov [mode_three_tile + 43*18], cx
    mov [mode_four_tile + 43*18], cx
    mov [mode_five_tile + 43*18], cx
    mov [actor_health + 61*2], si
    mov [saved_actor_lotag + 61*2], di
    mov [actor_destination_y + 61*16], ebp
    mov edi, 0xffffda00
    mov [actor_health + 43*2], dx
    mov [actor_board + 61], al
    mov [0x775a4], ebx
    xor ecx, ecx
    xor esi, esi
    mov edx, 0xffffda00
    mov ah, 0x10
    mov bl, 0x5
    mov [actor_first_waypoint + 43*4], cx
    mov [actor_destination_x + 61*16], edi
    mov [actor_z_offset + 62*4], esi
    mov edi, 0x8f8
    mov [0x775a0], edx
    mov [actor_sequence_initial + 61], ah
    mov [actor_mode + 61], bl
    xor ch, ch
    mov dl, 0x2
    mov eax, 0x966
    mov ebx, 0x8f8
    mov [actor_enabled + 61], ch
    mov [mode_two_tile + 62*18], di
    mov [mode_three_tile + 62*18], di
    mov [mode_four_tile + 62*18], di
    mov ecx, 0x1c48
    mov [actor_projectile_type + 61], dl
    mov [actor_base_tile + 61*18], ax
    mov [mode_one_tile + 61*18], ax
    mov [mode_two_tile + 61*18], bx
    mov [mode_three_tile + 61*18], bx
    mov [mode_four_tile + 61*18], bx
    mov [mode_five_tile + 61*18], ax
    xor edi, edi
    mov dh, 0x1
    mov [0x775a8], ecx
    mov [actor_destination_x + 62*16], edi
    mov [actor_destination_y + 62*16], edi
    xor eax, eax
    xor bh, bh
    mov cl, 0x4
    mov [actor_profile + 61], dh
    mov [actor_first_waypoint + 61*4], ax
    mov [actor_enabled + 62], bh
    mov eax, 0xffffa180
    mov edx, 0xfffff780
    mov ebx, 0x1400
    mov [actor_board + 62], cl
    mov ecx, 0x1200
    mov [actor_destination_parameter_one + 61*16], eax
    mov [actor_destination_parameter_two + 61*16], edx
    mov [0x775ac], ebx
    mov edx, 0x3e8
    mov al, 0x2
    mov ebx, 0x565
    mov [0x775b0], ecx
    mov ch, 0x10
    mov [actor_health + 62*2], dx
    mov [actor_projectile_type + 62], al
    mov [saved_actor_lotag + 62*2], bx
    mov ah, 0x1
    mov dl, 0x6
    mov [actor_sequence_initial + 62], ch
    mov ecx, 0x966
    mov [actor_profile + 62], ah
    mov [first_actor_mode], dl
    mov [actor_base_tile + 62*18], cx
    mov esi, ecx
    mov [mode_one_tile + 62*18], cx
    mov [mode_five_tile + 62*18], cx
    xor esi, ecx
    mov [mode_six_tile + 62*18], cx
    mov [actor_first_waypoint + 62*4], si
    mov bl, 0x4
    mov ecx, 0x13c0
    mov ebp, 0x13c0
    mov esi, 0x1c00
    mov [actor_destination_parameter_one + 62*16], edi
    mov [actor_destination_parameter_two + 62*16], edi
    mov [actor_z_offset + 63*4], edi
    xor eax, eax
    xor edx, edx
    mov edi, 0x3e8
    mov [actor_board + 63], bl
    mov [0x775bc], ecx
    mov [actor_destination_y + 63*16], ebp
    mov [0x775cc], esi
    xor dh, ah
    mov ebx, 0x23c0
    mov cl, 0x2
    mov eax, 0x1365
    mov esi, 0x565
    mov [actor_enabled + 63], dh
    mov [actor_health + 63*2], di
    xor ebp, ebp
    mov edx, 0x966
    mov edi, 0x23c0
    mov [0x775b8], ebx
    mov [actor_projectile_type + 63], cl
    mov [saved_actor_lotag + 63*2], ax
    mov [saved_actor_lotag + 64*2], si
    mov [actor_destination_x + 64*16], ebp
    mov [actor_destination_y + 64*16], ebp
    mov [actor_destination_parameter_one + 64*16], ebp
    mov [actor_destination_parameter_two + 64*16], ebp
    mov [0x775d4], ebp
    mov [actor_z_offset + 65*4], ebp
    mov [saved_actor_lotag + 65*2], si
    mov bh, 0x10
    mov ch, 0x1
    mov [actor_base_tile + 63*18], dx
    mov [mode_one_tile + 63*18], dx
    mov [mode_five_tile + 63*18], dx
    mov [mode_six_tile + 63*18], dx
    mov [actor_destination_x + 63*16], edi
    xor al, al
    mov edx, 0x1cc0
    mov [actor_sequence_initial + 63], bh
    mov [actor_profile + 63], ch
    mov [second_actor_mode], al
    xor edi, edi
    mov ecx, 0x8f8
    mov ebx, 0x5
    mov eax, 0x3980
    mov [actor_destination_parameter_two + 63*16], edx
    mov [actor_z_offset + 64*4], edi
    mov dl, 0x4
    mov edi, 0x966
    mov [mode_two_tile + 63*18], cx
    mov [mode_three_tile + 63*18], cx
    mov [mode_four_tile + 63*18], cx
    mov [actor_first_waypoint + 63*4], bx
    mov [actor_destination_parameter_one + 63*16], eax
    mov ebx, 0xffffd400
    mov ecx, 0x100
    mov [actor_board + 64], dl
    mov [actor_base_tile + 64*18], di
    mov [mode_one_tile + 64*18], di
    mov [mode_five_tile + 64*18], di
    xor ah, ah
    mov dh, 0x10
    mov edi, 0xd
    mov [actor_enabled + 64], ah
    mov [0x775c4], ebx
    mov [0x775c8], ecx
    mov ecx, 0x3e8
    mov bl, 0x2
    mov al, 0x4
    mov [actor_sequence_initial + 64], dh
    mov [actor_first_waypoint + 64*4], di
    mov edx, 0x8f8
    mov edi, 0x1c00
    mov [actor_health + 64*2], cx
    mov [actor_projectile_type + 64], bl
    mov [actor_board + 65], al
    mov bh, 0x1
    mov cl, 0x3
    mov ah, 0x10
    mov [mode_two_tile + 64*18], dx
    mov [mode_three_tile + 64*18], dx
    mov [mode_four_tile + 64*18], dx
    mov [0x775d8], edi
    mov [mode_two_tile + 65*18], dx
    mov [actor_profile + 64], bh
    mov [actor_mode + 64], cl
    mov [actor_sequence_initial + 65], ah
    mov [actor_projectile_type + 65], bl
    mov [actor_profile + 65], bh
    mov eax, 0x3e8
    xor ch, ch
    mov bl, 0x3
    mov [actor_enabled + 65], ch
    mov [actor_health + 65*2], ax
    mov [actor_mode + 65], bl
    mov ecx, 0xffffe700
    mov ebx, 0x966
    mov [0x775d0], ecx
    mov [actor_base_tile + 65*18], bx
    mov [mode_one_tile + 65*18], bx
    mov cl, 0x4
    mov esi, 0xffffde00
    mov edi, 0x1280
    mov [mode_three_tile + 65*18], dx
    mov [mode_four_tile + 65*18], dx
    mov [mode_five_tile + 65*18], bx
    mov [actor_destination_x + 65*16], ebp
    mov [actor_destination_y + 65*16], ebp
    mov [actor_destination_parameter_one + 65*16], ebp
    mov [actor_destination_parameter_two + 65*16], ebp
    xor eax, eax
    mov ebx, 0x12
    mov ebp, 0x1c00
    mov dl, 0x3
    mov [actor_board + 66], cl
    mov [0x775dc], esi
    mov [0x775e0], edi
    mov [actor_z_offset + 66*4], eax
    mov ch, 0x10
    mov esi, 0x565
    mov edi, 0x966
    mov [actor_first_waypoint + 65*4], bx
    mov [0x775e4], ebp
    mov [actor_mode + 66], dl
    mov edx, 0x8f8
    mov ebp, 0x1980
    mov [actor_sequence_initial + 66], ch
    mov [saved_actor_lotag + 66*2], si
    mov [actor_base_tile + 66*18], di
    mov [mode_one_tile + 66*18], di
    mov [mode_five_tile + 66*18], di
    xor ebx, ebx
    mov ecx, 0x3e8
    mov edi, 0x17
    mov esi, 0x8f8
    mov [mode_two_tile + 66*18], dx
    mov [mode_three_tile + 66*18], dx
    mov [mode_four_tile + 66*18], dx
    mov [0x775ec], ebp
    mov [actor_destination_y + 67*16], ebp
    xor bh, ah
    mov al, 0x2
    mov ebp, 0x1d80
    mov [actor_enabled + 66], bh
    mov [actor_health + 66*2], cx
    mov [actor_first_waypoint + 66*4], di
    mov [actor_health + 67*2], cx
    mov [mode_two_tile + 67*18], si
    mov [mode_three_tile + 67*18], si
    mov [mode_four_tile + 67*18], si
    xor edx, edx
    mov bl, 0x4
    mov edi, 0xffffb200
    mov cl, 0x2
    mov esi, 0xe80
    mov [actor_projectile_type + 66], al
    mov [actor_destination_x + 66*16], edx
    mov [actor_destination_y + 66*16], edx
    mov [actor_destination_parameter_one + 66*16], edx
    mov [actor_destination_parameter_two + 66*16], edx
    mov [0x775f8], ebp
    mov ah, 0x1
    mov [actor_board + 67], bl
    mov [0x775e8], edi
    mov [actor_projectile_type + 67], cl
    mov [actor_destination_x + 67*16], edi
    mov [actor_destination_parameter_two + 67*16], esi
    xor dh, dh
    mov bh, 0x10
    mov ch, 0x1
    mov edi, 0x200
    mov [actor_profile + 66], ah
    mov [actor_enabled + 67], dh
    mov edx, 0x1465
    mov [actor_sequence_initial + 67], bh
    mov [actor_profile + 67], ch
    mov [actor_mode + 67], bl
    mov [0x775f4], edi
    xor eax, eax
    mov ebx, 0x966
    mov ecx, 0xffffca80
    mov [actor_z_offset + 67*4], eax
    mov [saved_actor_lotag + 67*2], dx
    mov dl, 0x4
    mov [actor_base_tile + 67*18], bx
    mov [mode_one_tile + 67*18], bx
    mov [mode_five_tile + 67*18], bx
    mov [actor_destination_parameter_one + 67*16], ecx
    xor ah, ah
    mov ecx, 0x3e8
    mov [actor_enabled + 68], ah
    mov [actor_board + 68], dl
    xor ebx, ebx
    mov dh, 0x10
    mov [actor_first_waypoint + 67*4], bx
    mov [actor_health + 68*2], cx
    xor eax, eax
    mov bl, 0x2
    mov [actor_z_offset + 68*4], eax
    mov [actor_sequence_initial + 68], dh
    mov [actor_projectile_type + 68], bl
    mov esi, 0x1565
    mov bh, 0x1
    mov edi, 0x966
    mov ecx, 0xfffff880
    mov al, 0x4
    mov [actor_mode + 68], dl
    mov [actor_destination_y + 68*16], ebp
    mov edx, 0x8f8
    mov ebp, 0x2200
    mov [saved_actor_lotag + 68*2], si
    mov [actor_profile + 68], bh
    mov [actor_base_tile + 68*18], di
    mov [mode_one_tile + 68*18], di
    mov [mode_five_tile + 68*18], di
    mov [actor_destination_parameter_one + 68*16], ecx
    mov [actor_board + 69], al
    mov [actor_projectile_type + 69], bl
    mov [actor_profile + 69], bh
    mov esi, 0x1000
    mov eax, 0x1c00
    mov bl, 0x3
    mov [mode_two_tile + 68*18], dx
    mov [mode_three_tile + 68*18], dx
    mov [mode_four_tile + 68*18], dx
    mov [0x77604], ebp
    xor edi, edi
    xor ch, ch
    mov edx, 0x200
    mov ebp, 0x2e80
    mov [actor_first_waypoint + 68*4], di
    mov [actor_destination_parameter_two + 68*16], esi
    mov [actor_enabled + 69], ch
    mov [0x77608], eax
    mov [actor_mode + 69], bl
    mov [actor_enabled + 70], ch
    mov edi, 0xffffee00
    mov ah, 0x10
    mov ebx, 0x966
    mov esi, 0x8f8
    mov cl, 0x4
    mov [actor_destination_x + 68*16], edx
    mov [0x7760c], ebp
    mov [0x77600], edi
    mov [actor_sequence_initial + 69], ah
    mov [actor_base_tile + 69*18], bx
    mov [mode_one_tile + 69*18], bx
    mov [mode_two_tile + 69*18], si
    mov [mode_three_tile + 69*18], si
    mov [mode_four_tile + 69*18], si
    mov [mode_five_tile + 69*18], bx
    mov [actor_board + 70], cl
    xor edx, edx
    mov eax, 0x3e8
    mov ebx, 0x1a
    mov ch, 0x10
    mov esi, 0x1865
    mov edi, 0x966
    mov [actor_z_offset + 69*4], edx
    mov edx, 0x1265
    mov [actor_health + 69*2], ax
    mov [actor_first_waypoint + 69*4], bx
    mov [actor_sequence_initial + 70], ch
    mov [saved_actor_lotag + 70*2], si
    mov [actor_base_tile + 70*18], di
    mov [mode_one_tile + 70*18], di
    mov [mode_five_tile + 70*18], di
    mov eax, 0x2800
    mov ecx, 0x3e8
    mov [saved_actor_lotag + 69*2], dx
    xor ebx, ebx
    xor edi, edi
    xor esi, esi
    mov edx, 0xffffe800
    mov [actor_destination_x + 69*16], ebx
    mov [actor_destination_y + 69*16], ebx
    mov [actor_destination_parameter_one + 69*16], ebx
    mov [actor_destination_parameter_two + 69*16], ebx
    mov [0x77610], eax
    mov [actor_z_offset + 70*4], ebx
    mov [actor_health + 70*2], cx
    mov [actor_first_waypoint + 70*4], di
    mov [actor_destination_y + 70*16], esi
    mov al, 0x2
    mov [0x77614], edx
    xor ecx, ecx
    mov edx, 0x8f8
    mov [actor_projectile_type + 70], al
    mov [actor_destination_x + 70*16], ecx
    mov [actor_destination_parameter_one + 70*16], ecx
    mov [actor_destination_parameter_two + 70*16], ecx
    mov ah, 0x1
    mov [mode_two_tile + 70*18], dx
    mov [mode_three_tile + 70*18], dx
    mov [mode_four_tile + 70*18], dx
    mov [actor_profile + 70], ah
    xor dh, dh
    mov [actor_mode + 70], al
    mov [actor_enabled + 71], dh
    mov bl, 0x4
    mov edx, 0x2a00
    mov eax, 0x3e8
    mov esi, 0x8f8
    mov [0x77618], ebp
    mov [actor_z_offset + 71*4], ecx
    mov [actor_first_waypoint + 71*4], di
    mov cl, 0x2
    mov edi, 0x966
    mov [actor_board + 71], bl
    mov [0x7761c], edx
    mov [actor_health + 71*2], ax
    mov [mode_two_tile + 71*18], si
    mov [mode_three_tile + 71*18], si
    mov [mode_four_tile + 71*18], si
    xor ebp, ebp
    mov ebx, 0xffffe800
    mov edx, 0x1665
    mov [actor_projectile_type + 71], cl
    mov [actor_base_tile + 72*18], di
    mov [mode_one_tile + 72*18], di
    mov [mode_five_tile + 72*18], di
    mov [actor_destination_x + 72*16], ebp
    mov [actor_destination_y + 72*16], ebp
    mov [actor_destination_parameter_one + 72*16], ebp
    mov [actor_destination_parameter_two + 72*16], ebp
    mov [actor_z_offset + 73*4], ebp
    xor esi, esi
    xor ah, ah
    mov ch, 0x1
    mov [0x77620], ebx
    mov [saved_actor_lotag + 71*2], dx
    mov [actor_destination_x + 71*16], esi
    mov [actor_destination_y + 71*16], esi
    mov [actor_destination_parameter_one + 71*16], esi
    mov [actor_destination_parameter_two + 71*16], esi
    mov [actor_enabled + 72], ah
    mov [actor_z_offset + 72*4], esi
    xor edi, edi
    mov bh, 0x10
    mov dl, 0x4
    mov esi, 0x1765
    mov al, 0x4
    mov [actor_profile + 71], ch
    mov [actor_mode + 71], cl
    mov [actor_first_waypoint + 72*4], di
    mov ecx, 0xfffff000
    mov [actor_sequence_initial + 71], bh
    mov [actor_board + 72], dl
    mov [saved_actor_lotag + 72*2], si
    mov [actor_board + 73], al
    mov ebx, 0x966
    mov edx, 0x2e80
    mov esi, 0xfffff000
    mov ah, 0x10
    mov [0x7762c], ecx
    mov ecx, 0x3e8
    mov [actor_base_tile + 71*18], bx
    mov [mode_one_tile + 71*18], bx
    mov [mode_five_tile + 71*18], bx
    mov [0x77624], edx
    mov [0x77638], esi
    mov [actor_sequence_initial + 73], ah
    mov ebx, 0x600
    mov dh, 0x10
    mov eax, 0x3e8
    mov esi, 0x8f8
    mov [actor_health + 72*2], cx
    mov [0x77628], ebx
    mov [actor_sequence_initial + 72], dh
    mov [actor_health + 73*2], ax
    mov [mode_two_tile + 73*18], si
    mov [mode_three_tile + 73*18], si
    mov [mode_four_tile + 73*18], si
    mov bl, 0x2
    mov edx, 0x8f8
    mov [actor_projectile_type + 72], bl
    mov [mode_two_tile + 72*18], dx
    mov [mode_three_tile + 72*18], dx
    mov ecx, edx
    mov [mode_four_tile + 72*18], dx
    mov bh, 0x1
    xor ch, dh
    mov dl, 0x2
    mov [actor_profile + 72], bh
    mov [actor_mode + 72], bl
    mov [actor_enabled + 73], ch
    mov ebx, 0x2e80
    mov ecx, 0x800
    mov [actor_projectile_type + 73], dl
    mov edx, 0x1765
    mov [0x77630], ebx
    mov [0x77634], ecx
    mov bl, 0x2
    mov [saved_actor_lotag + 73*2], dx
    mov dh, 0x1
    mov [actor_mode + 73], bl
    mov ebx, 0x966
    mov [actor_profile + 73], dh
    mov [actor_base_tile + 73*18], bx
    mov [mode_one_tile + 73*18], bx
    mov [mode_five_tile + 73*18], bx
    mov cl, 0x4
    mov esi, 0xfffff700
    mov [actor_first_waypoint + 73*4], di
    mov [actor_destination_x + 73*16], ebp
    mov [actor_z_offset + 74*4], ebp
    mov [actor_profile + 74], dh
    xor eax, eax
    xor ebx, ebx
    mov edi, 0x1c48
    mov dl, 0x5
    mov ebp, 0x2c00
    mov [actor_destination_y + 73*16], eax
    mov [actor_destination_parameter_one + 73*16], eax
    mov [actor_destination_parameter_two + 73*16], eax
    mov [actor_board + 74], cl
    mov [0x77640], esi
    xor bh, ah
    mov ecx, 0xffffe000
    mov al, 0x2
    mov esi, 0x565
    mov [actor_enabled + 74], bh
    mov [0x77644], edi
    mov [actor_mode + 74], dl
    mov [0x77650], ebp
    mov edi, 0x966
    mov edx, 0x8f8
    mov ebx, 0x1380
    mov ebp, 0xb80
    mov [0x7763c], ecx
    mov [actor_projectile_type + 74], al
    mov [saved_actor_lotag + 74*2], si
    mov ch, 0x10
    mov eax, 0xffffe000
    mov esi, 0xffffe480
    mov [actor_base_tile + 74*18], di
    mov [mode_one_tile + 74*18], di
    mov [mode_two_tile + 74*18], dx
    mov [mode_three_tile + 74*18], dx
    mov [mode_four_tile + 74*18], dx
    mov [mode_five_tile + 74*18], di
    mov [actor_destination_parameter_one + 74*16], ebx
    mov [0x77694], ebp
    mov edx, 0xfffff700
    mov bl, 0x4
    mov [actor_sequence_initial + 74], ch
    mov [actor_destination_x + 74*16], eax
    mov [0x77648], esi
    xor edi, edi
    mov ecx, 0x3e8
    mov esi, 0x8f8
    mov [actor_first_waypoint + 74*4], di
    mov [actor_destination_y + 74*16], edx
    mov [actor_destination_parameter_two + 74*16], edx
    mov [actor_board + 75], bl
    xor eax, eax
    mov edi, 0xffffde00
    mov bh, 0x10
    mov [actor_health + 74*2], cx
    mov [actor_z_offset + 75*4], eax
    mov [actor_health + 75*2], cx
    mov [mode_two_tile + 75*18], si
    mov [mode_three_tile + 75*18], si
    mov [mode_four_tile + 75*18], si
    xor dh, dh
    mov cl, 0x2
    mov al, 0x3
    mov esi, 0x500
    mov [actor_enabled + 75], dh
    mov [0x7764c], edi
    mov [actor_sequence_initial + 75], bh
    mov edx, 0x565
    mov ebx, 0x966
    mov edi, 0xffff5000
    mov [actor_projectile_type + 75], cl
    mov [actor_mode + 75], al
    mov [saved_actor_lotag + 81*2], si
    mov ch, 0x1
    mov [saved_actor_lotag + 75*2], dx
    mov [actor_base_tile + 75*18], bx
    mov [mode_one_tile + 75*18], bx
    mov [mode_five_tile + 75*18], bx
    mov [0x77690], edi
    xor ah, ah
    mov ebx, 0x8
    mov edi, 0x8f8
    mov [actor_profile + 75], ch
    mov [actor_enabled + 81], ah
    mov [actor_mode + 81], ah
    xor edx, edx
    mov ecx, 0x3e8
    mov [actor_first_waypoint + 75*4], bx
    mov [actor_destination_x + 75*16], edx
    mov [actor_destination_y + 75*16], edx
    mov [actor_destination_parameter_one + 75*16], edx
    mov [actor_destination_parameter_two + 75*16], edx
    mov [actor_base_tile + 81*18], di
    mov dl, 0x5
    mov [actor_health + 81*2], cx
    xor ebx, ebx
    mov [actor_board + 81], dl
    mov [actor_z_offset + 81*4], ebx
    mov bl, 0x2
    mov dh, 0x10
    mov [actor_projectile_type + 81], bl
    mov bh, 0x1
    mov [actor_sequence_initial + 81], dh
    mov [actor_profile + 81], bh
    mov eax, 0x966
    mov ebp, 0x1100
    mov [mode_two_tile + 81*18], di
    mov [mode_three_tile + 81*18], di
    mov [mode_four_tile + 81*18], di
    xor edx, edx
    xor ebx, ebx
    xor ecx, ecx
    xor esi, esi
    mov [mode_one_tile + 81*18], ax
    mov [mode_five_tile + 81*18], ax
    mov [actor_destination_x + 81*16], edx
    mov [actor_destination_y + 81*16], ebx
    mov [actor_destination_parameter_one + 81*16], ecx
    mov [actor_destination_parameter_two + 81*16], esi
    mov [0x776a0], ebp
    mov [actor_z_offset + 82*4], edx
    xor edi, edi
    mov al, 0x5
    mov dl, 0x2
    mov ebp, 0x1700
    mov esi, 0x500
    mov [actor_first_waypoint + 81*4], di
    xor ch, ch
    xor bl, bl
    mov edi, 0xffff4d00
    mov [actor_enabled + 82], ch
    mov [actor_board + 82], al
    mov [actor_projectile_type + 82], dl
    mov [actor_mode + 82], bl
    mov [0x776ac], ebp
    mov [saved_actor_lotag + 83*2], si
    mov ah, 0x10
    mov edx, 0x1700
    mov ebx, 0x8f8
    mov ecx, 0x966
    mov ebp, 0x1d00
    mov [0x7769c], edi
    xor esi, esi
    mov edi, 0xffff4d80
    mov [actor_sequence_initial + 82], ah
    mov [saved_actor_lotag + 82*2], dx
    mov [actor_base_tile + 82*18], bx
    mov [mode_one_tile + 82*18], cx
    mov [mode_two_tile + 82*18], bx
    mov [mode_three_tile + 82*18], bx
    mov [mode_four_tile + 82*18], bx
    mov [mode_five_tile + 82*18], cx
    mov [actor_destination_parameter_two + 83*16], esi
    mov [0x776b8], ebp
    mov eax, 0x3e8
    mov dh, 0x1
    mov cl, 0x5
    mov [0x776a8], edi
    xor ebx, ebx
    mov edi, 0x8f8
    mov [actor_health + 82*2], ax
    mov [actor_profile + 82], dh
    mov [actor_first_waypoint + 82*4], bx
    mov [actor_board + 83], cl
    mov [actor_health + 83*2], ax
    mov ch, 0x10
    mov al, 0x2
    mov [actor_base_tile + 83*18], di
    mov [mode_two_tile + 83*18], di
    mov [mode_three_tile + 83*18], di
    mov [mode_four_tile + 83*18], di
    xor edx, edx
    xor ebx, ebx
    mov [actor_destination_x + 82*16], edx
    mov [actor_destination_y + 82*16], edx
    mov [actor_destination_parameter_one + 82*16], edx
    mov [actor_destination_parameter_two + 82*16], edx
    mov [actor_z_offset + 83*4], edx
    mov [actor_sequence_initial + 83], ch
    mov [actor_projectile_type + 83], al
    xor bh, dh
    xor edi, edi
    mov ah, 0x1
    mov [actor_enabled + 83], bh
    mov [actor_first_waypoint + 83*4], di
    xor dl, dl
    xor ecx, ecx
    mov edi, 0xffff5000
    mov [actor_profile + 83], ah
    mov [actor_mode + 83], dl
    mov [actor_destination_parameter_one + 83*16], ecx
    mov [actor_z_offset + 84*4], ecx
    xor ebx, ebx
    mov eax, 0x966
    mov [actor_destination_y + 83*16], ebx
    mov [0x776b4], edi
    xor edx, edx
    mov bl, 0x5
    mov [mode_one_tile + 83*18], ax
    mov [mode_five_tile + 83*18], ax
    mov [actor_destination_x + 83*16], edx
    mov [actor_board + 84], bl
    xor dh, dh
    mov bh, 0x10
    mov [actor_enabled + 84], dh
    mov [actor_sequence_initial + 84], bh
    mov eax, 0x3e8
    mov cl, 0x2
    mov edx, 0x1700
    mov ebx, 0x8f8
    mov edi, 0xffff8100
    mov ebp, 0x2100
    mov esi, 0x1765
    mov [actor_health + 84*2], ax
    mov [actor_projectile_type + 84], cl
    mov [saved_actor_lotag + 84*2], dx
    mov [actor_base_tile + 84*18], bx
    mov [mode_two_tile + 84*18], bx
    mov [mode_three_tile + 84*18], bx
    mov [mode_four_tile + 84*18], bx
    mov [0x776c0], edi
    mov [0x776c4], ebp
    mov [saved_actor_lotag + 85*2], si
    mov [actor_destination_y + 85*16], ebp
    mov ch, 0x1
    mov edi, 0x966
    mov esi, 0x680
    mov ebp, 0x2e00
    xor al, al
    xor ebx, ebx
    xor edx, edx
    mov [actor_profile + 84], ch
    mov [actor_mode + 84], al
    mov [actor_first_waypoint + 84*4], bx
    mov [actor_destination_x + 84*16], edx
    mov [actor_destination_y + 84*16], edx
    mov [actor_destination_parameter_one + 84*16], edx
    mov [actor_destination_parameter_two + 84*16], edx
    mov [actor_base_tile + 85*18], di
    mov [mode_one_tile + 85*18], di
    mov [mode_five_tile + 85*18], di
    mov [actor_destination_parameter_two + 85*16], esi
    mov [0x776d0], ebp
    mov ecx, 0x966
    mov dl, 0x5
    mov esi, 0x8f8
    xor ebx, ebx
    xor ah, ah
    xor edi, edi
    mov [mode_one_tile + 84*18], cx
    mov [mode_five_tile + 84*18], cx
    mov [actor_enabled + 85], ah
    mov [actor_board + 85], dl
    mov [actor_z_offset + 85*4], ebx
    mov [actor_first_waypoint + 85*4], di
    mov [mode_two_tile + 86*18], si
    mov [mode_three_tile + 86*18], si
    mov [mode_four_tile + 86*18], si
    mov dh, 0x10
    mov ecx, 0x3e8
    mov bl, 0x2
    mov al, 0x5
    mov edi, 0xffff9000
    mov [actor_sequence_initial + 85], dh
    mov [actor_health + 85*2], cx
    mov [actor_projectile_type + 85], bl
    mov [actor_board + 86], al
    mov [0x776cc], edi
    mov bh, 0x1
    mov cl, 0x4
    mov edx, 0x8f8
    xor eax, eax
    mov [actor_profile + 85], bh
    mov [actor_mode + 85], cl
    mov [mode_two_tile + 85*18], dx
    mov [mode_three_tile + 85*18], dx
    mov [mode_four_tile + 85*18], dx
    mov [actor_z_offset + 86*4], eax
    mov [actor_projectile_type + 86], bl
    mov [actor_profile + 86], bh
    mov edx, 0xffff8100
    mov ah, 0x10
    mov bl, 0x3
    mov [actor_destination_x + 85*16], edx
    mov ecx, edx
    mov [actor_destination_parameter_one + 85*16], edx
    mov [actor_sequence_initial + 86], ah
    mov [actor_mode + 86], bl
    mov eax, 0x3e8
    mov ebx, 0x966
    xor ch, dh
    mov edx, 0x565
    mov [actor_enabled + 86], ch
    mov [actor_health + 86*2], ax
    mov [actor_base_tile + 86*18], bx
    mov [mode_one_tile + 86*18], bx
    mov [mode_five_tile + 86*18], bx
    mov ebx, 0x3e
    mov [saved_actor_lotag + 86*2], dx
    xor edx, edx
    mov [actor_first_waypoint + 86*4], bx
    mov [actor_destination_x + 86*16], edx
    mov [actor_destination_y + 86*16], edx
    xor ebx, ebx
    mov [actor_destination_parameter_one + 86*16], edx
    xor bh, dh
    mov [actor_destination_parameter_two + 86*16], edx
    mov [actor_enabled + 87], bh
    mov cl, 0x5
    mov edi, 0xffff9f00
    mov ebp, 0x2280
    mov esi, 0x565
    mov bl, 0x5
    mov [actor_z_offset + 87*4], edx
    mov [actor_health + 87*2], ax
    mov dl, 0x3
    mov [actor_board + 87], cl
    mov [0x776d8], edi
    mov [0x776dc], ebp
    mov [saved_actor_lotag + 87*2], si
    mov [actor_board + 88], bl
    mov ch, 0x10
    mov edi, 0x966
    mov ebp, 0x3400
    mov bh, 0x10
    mov esi, 0x8f8
    mov [actor_mode + 87], dl
    mov edx, 0x8f8
    mov [actor_sequence_initial + 87], ch
    mov [actor_base_tile + 87*18], di
    mov [mode_one_tile + 87*18], di
    mov [mode_five_tile + 87*18], di
    mov [0x776e8], ebp
    mov [actor_sequence_initial + 88], bh
    mov [mode_two_tile + 88*18], si
    mov [mode_three_tile + 88*18], si
    mov [mode_four_tile + 88*18], si
    mov edi, 0x43
    mov ebx, 0x966
    mov ebp, 0x2b00
    mov esi, 0x565
    mov ecx, eax
    mov [mode_two_tile + 87*18], dx
    mov [mode_three_tile + 87*18], dx
    mov [mode_four_tile + 87*18], dx
    mov al, 0x2
    mov [actor_first_waypoint + 87*4], di
    mov [actor_base_tile + 88*18], bx
    mov [mode_one_tile + 88*18], bx
    mov [mode_five_tile + 88*18], bx
    mov [0x776f4], ebp
    mov [saved_actor_lotag + 89*2], si
    mov [actor_destination_y + 89*16], ebp
    xor edx, edx
    mov edi, 0xffff9b80
    mov ebx, 0x46
    mov [actor_projectile_type + 87], al
    mov [actor_destination_x + 87*16], edx
    mov [actor_destination_y + 87*16], edx
    mov [actor_destination_parameter_one + 87*16], edx
    mov [actor_destination_parameter_two + 87*16], edx
    mov ah, 0x1
    mov [0x776e4], edi
    mov [actor_first_waypoint + 88*4], bx
    xor dh, dh
    mov edi, 0xffffac80
    mov [actor_profile + 87], ah
    mov [actor_enabled + 88], dh
    xor ebx, ebx
    mov edx, 0x1765
    mov [0x776f0], edi
    mov [actor_z_offset + 89*4], ebx
    xor eax, eax
    mov bl, 0x2
    mov edi, 0x966
    mov [actor_z_offset + 88*4], eax
    mov [saved_actor_lotag + 88*2], dx
    mov eax, ecx
    mov [actor_projectile_type + 89], bl
    mov [actor_base_tile + 89*18], di
    mov [mode_one_tile + 89*18], di
    mov [mode_five_tile + 89*18], di
    xor edx, edx
    mov cl, 0x2
    mov bh, 0x1
    mov [actor_health + 88*2], ax
    mov [actor_destination_x + 88*16], edx
    mov [actor_destination_y + 88*16], edx
    mov [actor_destination_parameter_one + 88*16], edx
    mov [actor_destination_parameter_two + 88*16], edx
    xor edi, edi
    mov al, 0x3
    mov dl, 0x5
    mov [actor_projectile_type + 88], cl
    mov [actor_profile + 89], bh
    mov [actor_first_waypoint + 89*4], di
    mov ch, 0x1
    mov [actor_mode + 88], al
    mov [actor_board + 89], dl
    mov dh, 0x10
    mov [actor_profile + 88], ch
    xor ah, ah
    mov ecx, 0x3e8
    mov [actor_enabled + 89], ah
    mov [actor_sequence_initial + 89], dh
    mov edx, 0x8f8
    mov [actor_health + 89*2], cx
    mov cl, 0x4
    mov [mode_two_tile + 89*18], dx
    mov [mode_three_tile + 89*18], dx
    mov [mode_four_tile + 89*18], dx
    mov edx, 0xffffac80
    mov [actor_mode + 89], cl
    mov [actor_destination_x + 89*16], edx
    mov ecx, 0xffff9580
    mov al, 0x5
    mov edi, 0xffffc680
    mov edx, 0x1665
    mov esi, 0x8f8
    mov [actor_destination_parameter_two + 89*16], ebp
    mov [actor_projectile_type + 90], bl
    mov [actor_profile + 90], bh
    mov ebp, 0x4a80
    mov bl, 0x5
    mov [actor_destination_parameter_one + 89*16], ecx
    mov [actor_board + 90], al
    mov [0x776fc], edi
    mov [saved_actor_lotag + 90*2], dx
    mov [mode_two_tile + 90*18], si
    mov [mode_three_tile + 90*18], si
    mov [mode_four_tile + 90*18], si
    mov [actor_destination_x + 90*16], edi
    mov esi, 0x2980
    mov edi, 0xffffcd00
    mov dl, 0x4
    mov [0x77700], ebp
    mov [actor_mode + 90], bl
    mov [actor_destination_y + 90*16], ebp
    xor ch, ch
    xor eax, eax
    mov ebx, 0x966
    mov ebp, 0x2880
    mov [actor_enabled + 90], ch
    mov [actor_z_offset + 90*4], eax
    mov [actor_destination_parameter_two + 90*16], esi
    mov [0x77708], edi
    mov [0x7f6da], dl
    mov ah, 0x10
    mov ecx, 0xffffb000
    mov esi, 0x1a65
    mov edi, 0xa70
    mov edx, 0xffffcd00
    mov [actor_base_tile + 90*18], bx
    mov [mode_one_tile + 90*18], bx
    mov [mode_five_tile + 90*18], bx
    mov [0x7770c], ebp
    mov [0x72fb0], ebp
    mov ebp, 0x2780
    mov [actor_sequence_initial + 90], ah
    mov [actor_destination_parameter_one + 90*16], ecx
    mov [0x7d784], si
    mov [0x7b226], di
    mov [0x7b228], di
    mov [0x7b22a], di
    mov [0x7b22c], di
    mov [0x7b22e], di
    mov [0x7b230], di
    mov [0x7b232], di
    mov [0x72fac], edx
    xor ebx, ebx
    mov eax, 0x3e8
    mov cl, 0x5
    mov esi, 0x2b00
    mov edx, 0xfa0
    mov [actor_first_waypoint + 90*4], bx
    mov [0x77718], ebp
    mov bh, 0x2
    mov [actor_health + 90*2], ax
    mov [0x7eb1c], cl
    mov [0x72fb8], esi
    mov [0x7cfb2], dx
    mov ch, 0x10
    mov [0x7ed11], bh
    mov [0x7ed12], bh
    xor eax, eax
    mov bl, 0x5
    mov [0x79380], eax
    mov [0x7e53d], ch
    mov ecx, 0xfa0
    mov [0x7eb1d], bl
    xor al, al
    mov bh, 0x10
    mov [0x7cfb0], cx
    mov [0x7ef06], al
    mov ah, 0x1
    mov ecx, 0xffffaf80
    mov [0x7e53e], bh
    mov ebx, 0x1a65
    mov [0x7e927], ah
    mov [0x72fb4], ecx
    mov eax, edi
    xor cl, cl
    mov [0x7d786], bx
    mov [0x7ef07], cl
    xor eax, edi
    mov edi, 0xffffe080
    mov ch, 0x1
    mov [0x78bac], ax
    mov [0x77714], edi
    mov [0x7e928], ch
    xor eax, eax
    mov ecx, 0xa70
    mov [0x79384], eax
    mov al, 0x4
    mov [0x7b238], cx
    mov [0x7b23a], cx
    mov [0x7b23c], cx
    mov [0x7b23e], cx
    mov [0x7b240], cx
    mov [0x7f6db], al
    mov dl, 0x5
    mov bl, 0x2
    mov [0x7b242], cx
    mov [0x7b244], cx
    mov [0x72fbc], edi
    mov [0x72fc0], ebp
    xor esi, esi
    xor ah, ah
    mov ecx, 0xffffd180
    mov edi, 0xffffe500
    mov ebp, 0x3380
    mov [0x78bb0], si
    mov [0x7ed13], ah
    mov [0x7eb1e], dl
    mov [0x7ef08], bl
    mov esi, 0x4000
    mov dh, 0x10
    mov bh, 0x1
    mov [0x72fc4], ecx
    mov [0x77720], edi
    mov [0x77724], ebp
    mov [0x72fd0], ebp
    mov [0x72fd8], ebp
    xor eax, eax
    mov edi, 0x3e8
    mov cl, 0x4
    mov ebp, 0x800
    mov [0x72fc8], esi
    mov [0x79388], eax
    mov [0x7e53f], dh
    mov [0x7e929], bh
    mov eax, 0x1665
    mov edx, 0x966
    mov ebx, 0x3e8
    mov esi, 0x966
    mov [0x7cfb4], di
    mov [0x7f6dc], cl
    mov [0x77730], ebp
    mov [0x72fe0], ebp
    mov [0x72fe8], ebp
    mov [0x7773c], ebp
    mov ecx, 0x8f8
    mov edi, 0xffffb800
    mov [0x7d788], ax
    mov [0x7b24a], dx
    mov [0x7b24c], dx
    mov [0x7b254], dx
    mov [0x7cfb6], bx
    mov [0x7b25c], si
    mov [0x7b25e], si
    mov [0x7b266], si
    mov al, 0x5
    mov bl, 0x4
    mov [0x7b24e], cx
    mov [0x7b250], cx
    mov [0x7b252], cx
    mov [0x7772c], edi
    mov [0x72fdc], edi
    xor edx, edx
    xor esi, esi
    mov ecx, 0xffffb500
    mov edi, 0xffffca80
    mov [0x78bb4], dx
    mov [0x7eb1f], al
    mov [0x7f6dd], bl
    mov [0x78bb8], si
    mov edx, 0xffffe7d0
    mov [0x72fd4], ecx
    mov [0x77738], edi
    xor eax, eax
    xor bh, bh
    mov edi, 0x3e8
    mov [0x72fcc], edx
    mov [0x7938c], eax
    mov [0x7ed15], bh
    xor ch, ch
    mov ah, 0x10
    mov dl, 0x2
    mov [0x7ed14], ch
    mov [0x7cfb8], di
    mov ecx, 0x1865
    mov [0x7e540], ah
    mov [0x7ef09], dl
    mov dh, 0x1
    mov eax, 0x8f8
    mov [0x7d78a], cx
    mov ecx, 0x980
    mov [0x7e92a], dh
    mov [0x7b260], ax
    mov [0x7b262], ax
    mov [0x7b264], ax
    mov [0x7ef0a], dl
    mov [0x7e92b], dh
    mov dl, 0x3
    mov [0x72fe4], ecx
    xor eax, eax
    mov cl, 0x5
    mov [0x79390], eax
    mov [0x7f6de], dl
    mov eax, 0x565
    mov edx, 0x966
    mov [0x7eb20], cl
    mov ch, 0x10
    mov [0x7d78c], ax
    mov [0x7b26e], dx
    mov [0x7e541], ch
    mov ecx, 0x8f8
    mov bl, 0x5
    mov edi, 0xfffffb00
    mov esi, 0xa70
    mov [0x7b270], dx
    mov [0x7b278], dx
    mov [0x77748], ebp
    mov [0x73000], ebp
    mov [0x73008], ebp
    xor eax, eax
    mov edx, 0x49
    mov ebp, 0xffffe680
    mov [0x7b272], cx
    mov [0x7b274], cx
    mov [0x7b276], cx
    mov [0x7eb21], bl
    mov [0x77744], edi
    mov [0x79394], eax
    mov [0x7b280], si
    mov [0x7b282], si
    mov [0x7b284], si
    mov [0x7b286], si
    mov [0x7b288], si
    mov [0x7b28a], si
    mov [0x7b28c], si
    mov bh, 0x10
    mov al, 0x4
    mov [0x78bbc], dx
    mov edi, esi
    mov [0x77754], ebp
    mov [0x77760], ebp
    xor ecx, ecx
    mov [0x7e542], bh
    mov [0x7f6df], al
    xor edx, edx
    xor edi, esi
    mov ebx, 0xfa0
    mov esi, 0x8f8
    mov [0x72fec], edx
    mov [0x72ff0], edx
    mov [0x72ff4], edx
    mov [0x72ff8], edx
    mov [0x78bc0], di
    xor ah, ah
    mov dh, 0x2
    mov edi, 0xffffd980
    mov [0x7cfba], bx
    mov [0x7ed17], ah
    mov [0x7b296], si
    mov [0x7b298], si
    mov [0x7b29a], si
    mov bl, 0x2
    mov [0x7ed16], dh
    mov [0x77750], edi
    xor cl, dl
    xor eax, eax
    mov edx, 0xfffffb00
    mov edi, 0xffffeb00
    mov [0x7ef0b], cl
    mov [0x79398], eax
    mov [0x7ef0c], bl
    mov ecx, 0x1a65
    mov eax, 0x3e8
    mov bh, 0x1
    mov [0x72ffc], edx
    mov [0x7775c], edi
    mov dl, 0x5
    mov [0x7d78e], cx
    mov [0x7cfbc], ax
    mov [0x7e92d], bh
    mov ch, 0x1
    mov ebx, 0x966
    mov al, 0x5
    mov [0x7eb22], dl
    mov dh, 0x10
    mov [0x7e92c], ch
    mov [0x7b292], bx
    mov [0x7b294], bx
    mov [0x7b29c], bx
    mov [0x7eb23], al
    mov ecx, 0xffffae00
    mov ebx, 0x4c
    mov [0x7e543], dh
    mov edx, 0x1665
    mov [0x73004], ecx
    mov [0x78bc4], bx
    mov cl, 0x3
    mov [0x7d790], dx
    xor edx, edx
    mov [0x7f6e0], cl
    mov [0x7300c], edx
    mov [0x73010], edx
    mov [0x73014], edx
    xor ecx, ecx
    mov [0x73018], edx
    xor ch, dh
    mov [0x7939c], edx
    mov [0x7ed18], ch
    mov ah, 0x10
    mov ecx, 0x3e8
    mov dl, 0x2
    mov esi, 0x565
    mov bl, 0x3
    mov edi, 0x966
    mov ebp, 0xffffe480
    mov [0x7e544], ah
    mov [0x7cfbe], cx
    mov [0x7ef0d], dl
    mov [0x7d792], si
    mov [0x7f6e1], bl
    mov [0x7b2a4], di
    mov [0x7b2a6], di
    mov [0x7b2ae], di
    mov [0x7eb24], al
    mov [0x7776c], ebp
    mov [0x7e545], ah
    mov [0x7cfc0], cx
    mov [0x73030], ebp
    mov dh, 0x1
    mov edi, 0x50
    mov al, 0x2
    mov esi, 0x8f8
    mov ecx, 0xffffb500
    mov ebp, 0xffffd380
    xor ebx, ebx
    mov [0x7e92e], dh
    mov [0x78bc8], di
    mov [0x7ef0e], al
    mov [0x7b2ba], si
    mov [0x7b2bc], si
    mov [0x7b2be], si
    mov [0x73034], ecx
    mov [0x77778], ebp
    mov [0x73040], ebp
    mov edx, 0x8f8
    mov edi, 0xffffca00
    mov ah, 0x1
    mov esi, 0xffffcd80
    mov ecx, 0x3e8
    mov [0x7b2a8], dx
    mov [0x7b2aa], dx
    mov [0x7b2ac], dx
    mov [0x77768], edi
    mov [0x7e92f], ah
    mov [0x7302c], edi
    mov [0x73038], esi
    mov [0x77774], edi
    mov [0x7cfc2], cx
    mov cl, 0x2
    mov esi, 0x1865
    mov edi, 0x966
    xor edx, edx
    xor eax, eax
    mov [0x7301c], edx
    mov [0x73020], edx
    mov [0x73024], edx
    mov [0x73028], edx
    mov [0x793a0], edx
    mov [0x793a4], eax
    mov [0x7ef0f], cl
    mov [0x7d796], si
    mov [0x7b2c8], di
    mov [0x7b2ca], di
    mov [0x7b2d2], di
    xor bh, dh
    mov edx, 0x1565
    mov ch, 0x1
    mov esi, 0xffffea80
    mov [0x7ed19], bh
    xor edi, edi
    xor ah, ah
    mov ebx, 0x966
    mov [0x7d794], dx
    mov [0x7e930], ch
    mov [0x78bd0], di
    mov [0x73048], esi
    mov [0x7ed1b], ah
    mov dl, 0x4
    mov ecx, 0xffffb100
    mov [0x7b2b6], bx
    mov [0x7b2b8], bx
    mov [0x7b2c0], bx
    mov [0x7f6e2], dl
    xor ebx, ebx
    mov [0x73044], ecx
    mov [0x78bcc], bx
    xor dh, dh
    mov bl, 0x5
    mov [0x7ed1a], dh
    mov [0x7f6e3], dl
    mov edx, 0x8f8
    mov [0x7eb25], bl
    mov bh, 0x10
    mov [0x7b2cc], dx
    mov [0x7b2ce], dx
    mov [0x7b2d0], dx
    mov edx, 0xffffca00
    mov [0x7e546], bh
    mov [0x7303c], edx
    mov edi, 0xffffea00
    mov ebp, 0xffffcc00
    mov edx, 0x565
    mov cl, 0x4
    mov esi, 0x8f8
    mov [0x7eb26], bl
    mov [0x7e547], bh
    xor eax, eax
    mov bl, 0x2
    mov [0x77780], edi
    mov [0x77784], ebp
    mov [0x793a8], eax
    mov [0x7d798], dx
    mov [0x7f6e4], cl
    mov [0x7b2de], si
    mov [0x7b2e0], si
    mov [0x7b2e2], si
    mov [0x7304c], edi
    mov [0x73050], ebp
    mov [0x73058], ebp
    mov [0x7778c], edi
    mov eax, 0x3e8
    mov ecx, 0xffffd480
    mov ebp, 0xffffc280
    mov dl, 0x2
    mov esi, 0x565
    mov edi, 0x966
    mov [0x7ef10], bl
    mov bh, 0x1
    mov [0x7cfc4], ax
    mov [0x73054], ecx
    mov [0x77790], ebp
    mov [0x7ef11], dl
    mov [0x7d79a], si
    mov [0x7b2ec], di
    mov [0x7b2ee], di
    mov [0x7b2f6], di
    mov [0x73060], ebp
    mov [0x73068], ebp
    mov al, 0x5
    mov dh, 0x1
    mov ebp, 0xffffac80
    mov [0x7e931], bh
    xor ch, ch
    xor edi, edi
    mov ebx, 0x966
    mov [0x7ed1c], ch
    mov [0x7eb27], al
    mov [0x7e932], dh
    mov [0x78bd8], di
    mov [0x7779c], ebp
    mov ecx, 0x3e8
    mov edx, 0x8f8
    mov edi, 0x980
    mov [0x7b2da], bx
    mov [0x7b2dc], bx
    xor eax, eax
    mov [0x7b2e4], bx
    mov [0x793ac], eax
    mov [0x7cfc6], cx
    mov [0x7b2f0], dx
    mov [0x7b2f2], dx
    mov [0x7b2f4], dx
    mov [0x77798], edi
    xor ebx, ebx
    mov ah, 0x10
    mov edx, 0xffffea00
    mov ecx, 0xffffd580
    mov edi, 0x54
    mov [0x78bd4], bx
    mov bl, 0x4
    mov [0x7e548], ah
    mov [0x7305c], edx
    mov [0x73064], ecx
    mov [0x78bdc], di
    mov eax, 0x67
    mov cl, 0x5
    mov [0x7f6e5], bl
    xor edx, edx
    mov bh, 0x2
    mov [0x7eb28], cl
    mov [0x793b0], edx
    mov ch, 0x10
    mov edx, 0xfa0
    mov [0x7ed1d], bh
    mov ebx, 0x1a65
    mov [0x7e549], ch
    mov [0x7cfc8], dx
    mov ecx, 0xa70
    mov [0x7d79c], bx
    xor dl, dl
    mov bl, 0x3
    mov [0x7ef12], dl

section .retained_3 align=1 vstart=0x20c44 follows=.retained_2
    mov dh, 0x1
    mov [0x7f6e6], bl
    xor ebx, ebx
    mov [0x7e933], dh

section .retained_4_idx_1 align=1 vstart=0x20c86 follows=.retained_3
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
