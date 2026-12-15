; Update movement, animation, and close-range attacks for actor profile one, mode one.
BITS 32
ORG 0x15411

absolute_int equ 0x6032c
change_sprite_sector equ 0x50bc3
sprite_tile equ 0x2040ae
player_angle equ 0x6308c
actor_clock equ 0x770b8
ticks_per_step equ 0x7a994
sector_hitag equ 0x27c3c4
sprite_angle equ 0x2040bc
sine_table equ 0x2300a0
force_attack_frame equ 0x6f87c
actor_last_frame_clock equ 0x80efc
target_distance equ 0x81ea4

; Unlinked holes preserve label positions for actor_profile_one_mode_one.c.
update_actor_profile_one_mode_one:
    times 35 db 0 ; C entry
    je near .return
    times 32 db 0 ; C reaction_gate
    jne near .return
    times 14 db 0 ; C reaction

.check_reaction:
    times 29 db 0 ; C reaction

.handle_reaction:
    times 33 db 0 ; C reaction

.choose_reaction:
    times 32 db 0 ; C reaction

.show_reaction_frame:
    times 54 db 0 ; C reaction
    jmp near .play_sound_and_return

.show_alternate_reaction:
    times 69 db 0 ; C distance

.measure_target:
    times 67 db 0 ; C distance
    mov dx, word [player_angle]
    cwde
    movsx edx, dx
    sub eax, edx
    call absolute_int
    movsx edx, ax
    mov dword [esp + 0x14], eax
    cmp edx, 0x400
    times 13 db 0 ; C angle_wrap

.check_close_attack:
    times 26 db 0 ; C angle_wrap
    jl near .check_walk_range
    add edx, 0x46
    cmp esi, edx
    jg near .check_walk_range
    times 23 db 0 ; C attack_age
    jg short .check_last_attack_frame
    cmp word [force_attack_frame], 0
    je short .check_attack_cooldown

.check_last_attack_frame:
    movsx esi, di
    movsx edx, ax
    add esi, 0x46
    cmp edx, esi
    jne short .check_attack_cooldown
    movsx eax, word [esp + 0x1c]
    imul eax, eax, 0x2c
    jmp near .reset_idle_tile

.check_attack_cooldown:
    times 134 db 0 ; C impact

.play_player_hit_sound:
    times 9 db 0 ; C impact

.adjust_player_horizon:
    times 34 db 0 ; C impact

.center_horizon:
    times 15 db 0 ; C impact

.lower_horizon:
    times 15 db 0 ; C impact

.check_horizon_below_center:
    times 31 db 0 ; C impact

.check_walk_range:
    movsx edx, di
    lea ebp, [edx + 0x41]
    movsx esi, ax
    cmp esi, ebp
    jl near .check_stationary_frames
    lea ebp, [edx + 0x44]
    cmp esi, ebp
    jg near .check_stationary_frames
    add edx, 0x43
    add edi, 0x37
    cmp esi, edx
    jne short .advance_walk_frame
    movsx edx, word [esp]
    shl edx, 2
    mov eax, dword [actor_clock]
    sub eax, dword [edx + actor_last_frame_clock]
    cmp eax, 0x14
    jle near .move_toward_target
    movsx eax, word [esp + 0x1c]
    imul eax, eax, 0x2c
    mov esi, dword [actor_clock]
    mov dword [edx + actor_last_frame_clock], esi
    mov si, word [eax + sprite_tile]
    inc esi
    movsx edx, si
    mov word [eax + sprite_tile], si
    cmp edx, ebp
    jle short .move_toward_target
    jmp short .wrap_walk_frame

.advance_walk_frame:
    movsx edx, word [esp]
    shl edx, 2
    mov eax, dword [actor_clock]
    sub eax, dword [edx + actor_last_frame_clock]
    cmp eax, 0xa
    jle short .move_toward_target
    movsx eax, word [esp + 0x1c]
    imul eax, eax, 0x2c
    mov esi, dword [actor_clock]
    mov dword [edx + actor_last_frame_clock], esi
    mov dx, word [eax + sprite_tile]
    inc edx
    mov word [eax + sprite_tile], dx
    movsx edx, dx
    cmp edx, ebp
    times 2 db 0 ; C last_walk_step

.wrap_walk_frame:
    times 7 db 0 ; C last_walk_step

.move_toward_target:
    times 8 db 0 ; C last_walk_step
    imul ecx, dword [ticks_per_step]
    times 76 db 0 ; C walk_position
    lea edx, [esp + 0x18]
    push eax
    times 73 db 0 ; C walk_clip
    jge near .return
    cmp word [esp + 0x18], 0
    jl near .return
    movsx eax, word [edx + sector_hitag]
    test ah, 0x80
    jne near .return
    times 87 db 0 ; C walk_floor
    je near .return
    mov edx, ebx
    mov eax, ebp
    call change_sprite_sector
    jmp near .return

.check_stationary_frames:
    movsx edx, di
    movsx ebx, ax
    lea ecx, [edx + 0x3b]
    cmp ebx, ecx
    jl short .check_second_frame_range
    lea ebp, [edx + 0x3c]
    cmp ebx, ebp
    jg short .check_second_frame_range
    times 22 db 0 ; C strike_age
    jle near .return
    times 20 db 0 ; C strike_tick
    mov si, word [eax + sprite_tile]
    inc esi
    movsx edx, si
    mov word [eax + sprite_tile], si
    cmp edx, ebp

.check_stationary_wrap:
    jle near .return

.reset_idle_tile:
    add edi, 0x37
    mov word [eax + sprite_tile], di
    jmp near .return

.check_second_frame_range:
    movsx edx, di
    cwde
    lea ebx, [edx + 0x3d]
    cmp eax, ebx
    jl short .choose_action
    lea ebx, [edx + 0x3f]
    times 26 db 0 ; C swing_age
    jle near .return
    times 20 db 0 ; C swing_tick
    mov cx, word [eax + sprite_tile]
    inc ecx
    movsx edx, cx
    mov word [eax + sprite_tile], cx
    cmp edx, ebx
    jmp short .check_stationary_wrap

.choose_action:
    times 42 db 0 ; C choose_action

.choose_idle_frame:
    times 68 db 0 ; C choose_action

.reset_frame_counter:
    times 47 db 0 ; C choose_action

.check_random_action:
    times 91 db 0 ; C choose_action

.check_action:
    times 15 db 0 ; C choose_action
    jle near .move_along_sprite_angle
    times 22 db 0 ; C sidestep_age
    movsx ebx, word [esp + 0x1c]
    imul ebx, ebx, 0x2c
    movsx ebx, word [ebx + sprite_angle]
    lea edx, [ebx + 0x400]
    and edx, 0x7ff
    mov esi, dword [ticks_per_step]
    movsx edx, word [nosplit edx*2 + sine_table]
    imul edx, esi
    add ebx, 0x200
    times 24 db 0 ; C sidestep_direction
    shl edx, 3
    shl ebx, 3
    cmp eax, 2
    jne short .scale_action_motion
    neg edx
    times 2 db 0 ; C sidestep_position

.scale_action_motion:
    times 74 db 0 ; C sidestep_position
    lea ecx, [esp + 0x2c]
    lea eax, [esp + 0x20]
    push edx
    lea ebx, [esp + 0x1c]
    lea edx, [esp + 0x20]
    times 197 db 0 ; C sidestep_clip

.clear_action:
    times 11 db 0 ; C sidestep_clip

.move_along_sprite_angle:
    mov esi, dword [target_distance]
    cmp esi, 0x11d
    jle short .check_attack_clock
    cmp esi, 0x181
    times 11 db 0 ; C pursue

.check_attack_visibility:
    times 37 db 0 ; C pursue

.check_attack_clock:
    times 8 db 0 ; C pursue
    je near .return
    cmp dword [target_distance], 0x11d
    jg near .return
    times 32 db 0 ; C attack_height
    jge near .return
    times 13 db 0 ; C attack_roll
    jne short .check_other_attack_frame
    movsx eax, word [esp + 0x14]
    cmp eax, 0x3c
    times 39 db 0 ; C grab
    times 7 db 0 ; C grab_sprite_tile_store
    xor eax, eax
    times 39 db 0 ; C strikes

.check_other_attack_frame:
    times 98 db 0 ; C strikes

.second_attack_frame:
    times 57 db 0 ; C strikes

.play_sound_and_return:
    times 5 db 0 ; C strikes

.return:
    times 9 db 0 ; C strikes
