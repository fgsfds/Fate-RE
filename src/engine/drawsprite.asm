; Remaining world sprite control transfers in the bundled build.
; All targets and the shared return are supplied by the surrounding C runs.
BITS 32
ORG 0x4d75c

branch_0500 equ 0x4dbca
branch_0549 equ 0x4dc13
branch_0a69 equ 0x4e133
branch_143c equ 0x4eb06
branch_1452 equ 0x4eb1c
branch_1678 equ 0x4ed42
branch_18a5 equ 0x4ef6f
branch_2acd equ 0x50197
sprite_done equ 0x50266

drawsprite_width_exit:
    jle near sprite_done

section .sprite_height_exit align=1 vstart=0x4d76a follows=.text
    jle near sprite_done

section .sprite_owner_exit align=1 vstart=0x4d779 follows=.sprite_height_exit
    jl near sprite_done

section .sprite_x_repeat_exit align=1 vstart=0x4d787 follows=.sprite_owner_exit
    jbe near sprite_done

section .sprite_y_repeat_exit align=1 vstart=0x4d791 follows=.sprite_x_repeat_exit
    jbe near sprite_done

section .sprite_wall_branch align=1 vstart=0x4d855 follows=.sprite_y_repeat_exit
    jne near branch_0a69

section .sprite_clip_rows_exit align=1 vstart=0x4db30 follows=.sprite_wall_branch
    jge near sprite_done

section .sprite_texture_clip_branch align=1 vstart=0x4dbc8 follows=.sprite_clip_rows_exit
    jmp short branch_0549

section .sprite_clip_columns_loop align=1 vstart=0x4dc15 follows=.sprite_texture_clip_branch
    jle short branch_0500

section .sprite_clip_hidden_exit align=1 vstart=0x4dd37 follows=.sprite_clip_columns_loop
    je near sprite_done

section .sprite_visibility_reject align=1 vstart=0x4de5f follows=.sprite_clip_hidden_exit
    je near sprite_done

section .sprite_face_exit align=1 vstart=0x4e12e follows=.sprite_visibility_reject
    jmp near sprite_done

section .sprite_wall_orientation_branch align=1 vstart=0x4e136 follows=.sprite_face_exit
    jne near branch_18a5

section .sprite_wall_depth_reject align=1 vstart=0x4e27c follows=.sprite_wall_orientation_branch
    jle near sprite_done

section .sprite_wall_one_sided_reject align=1 vstart=0x4e33f follows=.sprite_wall_depth_reject
    jne near sprite_done

section .sprite_wall_left_outside align=1 vstart=0x4e3aa follows=.sprite_wall_one_sided_reject
    jg near sprite_done

section .sprite_wall_left_zero_depth align=1 vstart=0x4e3b2 follows=.sprite_wall_left_outside
    je near sprite_done

section .sprite_wall_left_both_outside align=1 vstart=0x4e410 follows=.sprite_wall_left_zero_depth
    jg near sprite_done

section .sprite_wall_left_intersection_reject align=1 vstart=0x4e430 follows=.sprite_wall_left_both_outside
    je near sprite_done

section .sprite_wall_right_outside align=1 vstart=0x4e46f follows=.sprite_wall_left_intersection_reject
    jg near sprite_done

section .sprite_wall_right_zero_depth align=1 vstart=0x4e477 follows=.sprite_wall_right_outside
    je near sprite_done

section .sprite_wall_right_opposite_outside align=1 vstart=0x4e4d6 follows=.sprite_wall_right_zero_depth
    jg near sprite_done

section .sprite_wall_right_intercept_reject align=1 vstart=0x4e4f9 follows=.sprite_wall_right_opposite_outside
    je near sprite_done

section .sprite_wall_left_depth_reject align=1 vstart=0x4e527 follows=.sprite_wall_right_intercept_reject
    jl near sprite_done

section .sprite_wall_right_depth_reject align=1 vstart=0x4e537 follows=.sprite_wall_left_depth_reject
    jl near sprite_done

section .sprite_wall_interval_reject align=1 vstart=0x4e548 follows=.sprite_wall_right_depth_reject
    jg near sprite_done

section .sprite_occluder_max_join align=1 vstart=0x4eb02 follows=.sprite_wall_interval_reject
    jmp short branch_143c

section .sprite_occluder_sentinel_jump align=1 vstart=0x4eb21 follows=.sprite_occluder_max_join
    jmp near branch_1678

section .sprite_occluder_clip_jump align=1 vstart=0x4ebbf follows=.sprite_occluder_sentinel_jump
    jmp near branch_1678

section .sprite_cross_sector_jump align=1 vstart=0x4ec65 follows=.sprite_occluder_clip_jump
    je near branch_1452

section .sprite_rows_full_hidden align=1 vstart=0x4edc7 follows=.sprite_cross_sector_jump
    je near sprite_done

section .sprite_floor_axis_column_x_guard align=1 vstart=0x4f2d7 follows=.sprite_rows_full_hidden
    jge near sprite_done

section .sprite_floor_axis_column_y_guard align=1 vstart=0x4f2ea follows=.sprite_floor_axis_column_x_guard
    jge near sprite_done

section .sprite_floor_axis_row_x_guard align=1 vstart=0x4f365 follows=.sprite_floor_axis_column_y_guard
    jge near sprite_done

section .sprite_floor_axis_row_y_guard align=1 vstart=0x4f378 follows=.sprite_floor_axis_row_x_guard
    jge near sprite_done

section .sprite_floor_top_reject align=1 vstart=0x4f85a follows=.sprite_floor_axis_row_y_guard
    jle near sprite_done

section .sprite_floor_occlusion_solid_fully_hidden align=1 vstart=0x4ff31 follows=.sprite_floor_top_reject
    je near sprite_done

section .sprite_floor_material_width_gate align=1 vstart=0x50170 follows=.sprite_floor_occlusion_solid_fully_hidden
    je short branch_2acd
