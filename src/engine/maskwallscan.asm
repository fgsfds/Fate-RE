; Render clipped wall columns with transparent texels.
BITS 32

wallscan_timer_tail equ 0x49182
wallscan_return equ 0x49187

; Remaining entry operations at their original virtual addresses.
check_lower_endpoints equ 0x4922e
check_texture_cache equ 0x4924f
begin_column_setup equ 0x49265

section .save_frame_pointer align=1 vstart=0x49192 follows=.text
    push ebp

section .reject_width align=1 vstart=0x491fb follows=.save_frame_pointer
    jle short wallscan_return

section .reject_height align=1 vstart=0x49202 follows=.reject_width
    jle short wallscan_return

section .upper_endpoint_join align=1 vstart=0x49219 follows=.reject_height
    jle short check_lower_endpoints

section .reject_upper align=1 vstart=0x49228 follows=.upper_endpoint_join
    jg near wallscan_return

section .lower_endpoint_join align=1 vstart=0x4923b follows=.reject_upper
    jge short check_texture_cache

section .reject_lower align=1 vstart=0x49249 follows=.lower_endpoint_join
    jl near wallscan_return

section .cache_hit align=1 vstart=0x4925e follows=.reject_lower
    jne short begin_column_setup

; Remaining column setup operations at their original virtual addresses.
write_planar_mask equ 0x492ba
begin_linear_setup equ 0x492c8
begin_texture_setup equ 0x492da
begin_texture_height equ 0x49314
prepare_masked_raster equ 0x4935d

section .planar_mode_branch align=1 vstart=0x4926c follows=.cache_hit
    je short begin_linear_setup

section .planar_extent_branch align=1 vstart=0x492a0 follows=.planar_mode_branch
    jge short write_planar_mask

section .planar_vga_output align=1 vstart=0x492ba follows=.planar_extent_branch
    xor eax, eax
    mov edx, 0x3c5
    mov al, byte [esp + 0x58]
    out dx, al
    jmp short begin_texture_setup

section .texture_width_branch align=1 vstart=0x4930b follows=.planar_vga_output
    je short begin_texture_height

section .texture_height_branch align=1 vstart=0x49342 follows=.texture_width_branch
    je short prepare_masked_raster

; Remaining viewport trim operations at their original virtual addresses.
check_clipped_column equ 0x49385
locate_column_destination equ 0x493b1
publish_column_destination equ 0x493cd
locate_linear_destination equ 0x493d8
resume_column_draw equ 0x4958c
begin_viewport_trim equ 0x49379

section .open_column_branch align=1 vstart=0x4939f follows=.texture_height_branch
    jle short locate_column_destination

section .all_columns_clipped_branch align=1 vstart=0x493a5 follows=.open_column_branch
    jl short locate_column_destination

section .advance_clipped_column_branch align=1 vstart=0x493af follows=.all_columns_clipped_branch
    jmp short check_clipped_column

section .linear_destination_branch align=1 vstart=0x493b8 follows=.advance_clipped_column_branch
    je short locate_linear_destination

section .column_scan_continuation align=1 vstart=0x493d3 follows=.linear_destination_branch
    jmp near resume_column_draw

section .publish_linear_destination_branch align=1 vstart=0x493ea follows=.column_scan_continuation
    jmp short publish_column_destination

; Remaining single-column clipping branches at their original virtual addresses.
read_lower_clip equ 0x49419
publish_column_clip equ 0x4944d
begin_column_clip equ 0x493ec
advance_column_raster equ 0x49575

section .select_top_branch align=1 vstart=0x49415 follows=.publish_linear_destination_branch
    jle short read_lower_clip

section .select_bottom_branch align=1 vstart=0x49449 follows=.select_top_branch
    jl short publish_column_clip

section .skip_empty_column_branch align=1 vstart=0x49456 follows=.select_bottom_branch
    jle near advance_column_raster

; Remaining single-column texture branches and multiword operations at their original virtual addresses.
apply_texture_mask equ 0x494c5
scale_texture_column equ 0x494cf
shift_texture_column equ 0x494e9
prepare_row_raster equ 0x494f3

section .scale_visibility_product align=1 vstart=0x49476 follows=.skip_empty_column_branch
    imul ebx
    shrd eax, edx, 0x10

section .wrap_texture_x_branch align=1 vstart=0x494ad follows=.scale_visibility_product
    jl short scale_texture_column

section .texture_mask_branch align=1 vstart=0x494b4 follows=.wrap_texture_x_branch
    jne short apply_texture_mask

section .texture_column_divide align=1 vstart=0x494bb follows=.texture_mask_branch
    idiv esi

section .texture_scale_join align=1 vstart=0x494c3 follows=.texture_column_divide
    jmp short scale_texture_column

section .texture_row_shift_branch align=1 vstart=0x494d4 follows=.texture_scale_join
    jne short shift_texture_column

section .texture_row_join align=1 vstart=0x494e7 follows=.texture_row_shift_branch
    jmp short prepare_row_raster

; Remaining single-column raster loop branches at their original virtual addresses.
begin_four_column_groups equ 0x49bb8

section .single_column_end_branch align=1 vstart=0x49594 follows=.texture_row_join
    jg near begin_four_column_groups

section .single_column_continuation align=1 vstart=0x4959f follows=.single_column_end_branch
    jne near begin_column_clip
    jmp near begin_four_column_groups

; Remaining four-lane clip and texture branches.
begin_group_lane_setup equ 0x495aa
clip_group_lane equ 0x495bd
save_group_top equ 0x495e5
save_group_bottom equ 0x49611
prepare_group_texture equ 0x49632
mask_group_texture equ 0x49668
test_group_texture_height equ 0x4966a
shift_group_texture equ 0x49678
locate_group_texture equ 0x4967e
next_group_lane equ 0x496d8
test_group_lane equ 0x496df

section .group_first_lane_branch align=1 vstart=0x495b8 follows=.single_column_continuation
    jmp near test_group_lane

section .group_upper_bound_branch align=1 vstart=0x495e1 follows=.group_first_lane_branch
    jg short save_group_top

section .group_lower_bound_branch align=1 vstart=0x4960d follows=.group_upper_bound_branch
    jge short save_group_bottom

section .group_visible_lane_branch align=1 vstart=0x4961b follows=.group_lower_bound_branch
    jge short prepare_group_texture

section .group_invisible_lane_branch align=1 vstart=0x4962d follows=.group_visible_lane_branch
    jmp near next_group_lane

section .group_width_branch align=1 vstart=0x4964e follows=.group_invisible_lane_branch
    jl short test_group_texture_height

section .group_mask_branch align=1 vstart=0x49655 follows=.group_width_branch
    jne short mask_group_texture

section .group_texture_divide align=1 vstart=0x49662 follows=.group_mask_branch
    idiv esi

section .group_remainder_branch align=1 vstart=0x49666 follows=.group_texture_divide
    jmp short test_group_texture_height

section .group_height_branch align=1 vstart=0x4966f follows=.group_remainder_branch
    jne short shift_group_texture

section .group_multiply_branch align=1 vstart=0x49676 follows=.group_height_branch
    jmp short locate_group_texture

section .group_next_lane_branch align=1 vstart=0x496e1 follows=.group_multiply_branch
    jge near clip_group_lane

; Remaining palette selection branches and multiword products at their original virtual addresses.
lookup_inner_group_shades equ 0x4978d
calculate_group_row_bounds equ 0x49802
skip_group_raster equ 0x49b9c

section .skip_fully_clipped_group_branch align=1 vstart=0x496f0 follows=.group_next_lane_branch
    je near skip_group_raster

section .first_lane_visibility_product align=1 vstart=0x49711 follows=.skip_fully_clipped_group_branch
    imul ebx
    shrd eax, edx, 0x10

section .last_lane_visibility_product align=1 vstart=0x4974a follows=.first_lane_visibility_product
    imul ebx
    shrd eax, edx, 0x10

section .different_edge_shades_branch align=1 vstart=0x4976d follows=.last_lane_visibility_product
    jne short lookup_inner_group_shades

section .clipped_edge_shade_branch align=1 vstart=0x4977a follows=.different_edge_shades_branch
    jne short lookup_inner_group_shades

section .shared_shade_join align=1 vstart=0x4978b follows=.clipped_edge_shade_branch
    jmp short calculate_group_row_bounds

section .first_inner_visibility_product align=1 vstart=0x497ae follows=.shared_shade_join
    imul ebx
    shrd eax, edx, 0x10

section .second_inner_visibility_product align=1 vstart=0x497e6 follows=.first_inner_visibility_product
    imul ebx
    shrd eax, edx, 0x10

; Remaining shared-row bounds and fallback branches at their original virtual addresses.
take_second_trailing_top equ 0x49812
read_leading_tops equ 0x49814
compare_pair_tops equ 0x49821
take_trailing_top equ 0x49834
read_trailing_bottoms equ 0x49842
read_leading_bottoms equ 0x49852
compare_pair_bottoms equ 0x49860
take_trailing_bottom equ 0x49874
store_common_bottom equ 0x49882
check_first_fallback_lane equ 0x49896
check_second_fallback_lane equ 0x498d5
check_third_fallback_lane equ 0x4991a
check_fourth_fallback_lane equ 0x4995d
begin_common_raster_rows equ 0x499a8
draw_last_group_lane equ 0x49b97
finish_group_fallback equ 0x49b9c

section .compare_trailing_top_branch align=1 vstart=0x4980c follows=.second_inner_visibility_product
    jle short take_second_trailing_top

section .choose_trailing_top_join align=1 vstart=0x49810 follows=.compare_trailing_top_branch
    jmp short read_leading_tops

section .compare_leading_top_branch align=1 vstart=0x4981d follows=.choose_trailing_top_join
    jg short compare_pair_tops

section .compare_common_top_branch align=1 vstart=0x49823 follows=.compare_leading_top_branch
    jle short take_trailing_top

section .select_leading_top_branch align=1 vstart=0x4982e follows=.compare_common_top_branch
    jg short read_trailing_bottoms

section .select_leading_top_join align=1 vstart=0x49832 follows=.select_leading_top_branch
    jmp short read_trailing_bottoms

section .select_trailing_top_branch align=1 vstart=0x4983e follows=.select_leading_top_join
    jg short read_trailing_bottoms

section .compare_trailing_bottom_branch align=1 vstart=0x4984e follows=.select_trailing_top_branch
    jge short read_leading_bottoms

section .compare_leading_bottom_branch align=1 vstart=0x4985c follows=.compare_trailing_bottom_branch
    jl short compare_pair_bottoms

section .compare_common_bottom_branch align=1 vstart=0x49862 follows=.compare_leading_bottom_branch
    jge short take_trailing_bottom

section .select_leading_bottom_branch align=1 vstart=0x4986e follows=.compare_common_bottom_branch
    jl short store_common_bottom

section .select_leading_bottom_join align=1 vstart=0x49872 follows=.select_leading_bottom_branch
    jmp short store_common_bottom

section .select_trailing_bottom_branch align=1 vstart=0x4987e follows=.select_leading_bottom_join
    jl short store_common_bottom

section .common_clip_mask_branch align=1 vstart=0x4988c follows=.select_trailing_bottom_branch
    ja short check_first_fallback_lane

section .shared_row_range_branch align=1 vstart=0x49890 follows=.common_clip_mask_branch
    jl near begin_common_raster_rows

section .skip_fallback_lane_zero_branch align=1 vstart=0x498a1 follows=.shared_row_range_branch
    jne short check_second_fallback_lane

section .skip_fallback_lane_one_branch align=1 vstart=0x498e0 follows=.skip_fallback_lane_zero_branch
    jne short check_third_fallback_lane

section .skip_fallback_lane_two_branch align=1 vstart=0x49925 follows=.skip_fallback_lane_one_branch
    jne short check_fourth_fallback_lane

section .skip_fallback_lane_three_branch align=1 vstart=0x49968 follows=.skip_fallback_lane_two_branch
    jne near finish_group_fallback

section .fallback_last_lane_draw_branch align=1 vstart=0x499a3 follows=.skip_fallback_lane_three_branch
    jmp near draw_last_group_lane

; Remaining leading-lane and shared-band branches at their original virtual addresses.
test_leading_lane_one equ 0x499e5
test_leading_lane_two equ 0x49a23
test_leading_lane_three equ 0x49a63
test_shared_wall_band equ 0x49aa3
begin_trailing_wall_rows equ 0x49ac2

section .skip_group_leading_lane_zero_branch align=1 vstart=0x499ad follows=.fallback_last_lane_draw_branch
    jle short test_leading_lane_one

section .skip_group_leading_lane_one_branch align=1 vstart=0x499eb follows=.skip_group_leading_lane_zero_branch
    jle short test_leading_lane_two

section .skip_group_leading_lane_two_branch align=1 vstart=0x49a29 follows=.skip_group_leading_lane_one_branch
    jle short test_leading_lane_three

section .skip_group_leading_lane_three_branch align=1 vstart=0x49a69 follows=.skip_group_leading_lane_two_branch
    jle short test_shared_wall_band

section .skip_shared_group_band_branch align=1 vstart=0x49aa9 follows=.skip_group_leading_lane_three_branch
    jg short begin_trailing_wall_rows

; Remaining trailing-lane and group-loop branches at their original virtual addresses.
test_trailing_second_lane equ 0x49b06
test_trailing_third_lane equ 0x49b38
test_trailing_fourth_lane equ 0x49b6a
advance_clipped_group equ 0x49b9c
begin_wall_remainder equ 0x49d6f

section .skip_trailing_lane_zero_branch align=1 vstart=0x49add follows=.skip_shared_group_band_branch
    jle short test_trailing_second_lane

section .skip_trailing_lane_one_branch align=1 vstart=0x49b0e follows=.skip_trailing_lane_zero_branch
    jle short test_trailing_third_lane

section .skip_trailing_lane_two_branch align=1 vstart=0x49b40 follows=.skip_trailing_lane_one_branch
    jle short test_trailing_fourth_lane

section .skip_trailing_lane_three_branch align=1 vstart=0x49b72 follows=.skip_trailing_lane_two_branch
    jle short advance_clipped_group

section .next_group_or_remainder_branch align=1 vstart=0x49bc8 follows=.skip_trailing_lane_three_branch
    jge near begin_group_lane_setup
    jmp near begin_wall_remainder

; Remaining column exits, division, and VGA output at their original virtual addresses.
remainder_column_clip equ 0x49bd3
remainder_bottom_clip equ 0x49bfe
remainder_publish_clipping equ 0x49c32
remainder_use_texture_mask equ 0x49cab
remainder_scale_texture equ 0x49cb1
remainder_shift_texture equ 0x49ccb
remainder_raster_mapping equ 0x49cd5
remainder_advance_column equ 0x49d58
remainder_write_vga equ 0x49d9e
remainder_test_planar_step equ 0x49db3

section .remainder_upper_branch align=1 vstart=0x49bfa follows=.next_group_or_remainder_branch
    jg short remainder_bottom_clip

section .remainder_lower_branch align=1 vstart=0x49c2e follows=.remainder_upper_branch
    jl short remainder_publish_clipping

section .remainder_empty_branch align=1 vstart=0x49c3b follows=.remainder_lower_branch
    jle near remainder_advance_column

section .remainder_visibility_product align=1 vstart=0x49c58 follows=.remainder_empty_branch
    imul ebx
    shrd eax, edx, 0x10

section .remainder_texture_x_branch align=1 vstart=0x49c8e follows=.remainder_visibility_product
    jl short remainder_scale_texture

section .remainder_texture_mask_branch align=1 vstart=0x49c95 follows=.remainder_texture_x_branch
    jne short remainder_use_texture_mask

section .remainder_texture_divide align=1 vstart=0x49ca1 follows=.remainder_texture_mask_branch
    idiv ebp

section .remainder_texture_remainder_branch align=1 vstart=0x49ca9 follows=.remainder_texture_divide
    jmp short remainder_scale_texture

section .remainder_texture_height_branch align=1 vstart=0x49cb6 follows=.remainder_texture_remainder_branch
    jne short remainder_shift_texture

section .remainder_texture_scale_join align=1 vstart=0x49cc9 follows=.remainder_texture_height_branch
    jmp short remainder_raster_mapping

section .remainder_column_repeat_branch align=1 vstart=0x49d77 follows=.remainder_texture_scale_join
    jle near remainder_column_clip

section .remainder_planar_test_branch align=1 vstart=0x49d84 follows=.remainder_column_repeat_branch
    je short remainder_test_planar_step

section .remainder_lane_wrap_branch align=1 vstart=0x49d97 follows=.remainder_planar_test_branch
    jne short remainder_write_vga
    mov byte [esp + 0x58], 1

section .remainder_vga_output align=1 vstart=0x49dae follows=.remainder_lane_wrap_branch
    out dx, al

section .remainder_planar_step_branch align=1 vstart=0x49db8 follows=.remainder_vga_output
    jne near wallscan_timer_tail

section .remainder_last_lane_branch align=1 vstart=0x49dc6 follows=.remainder_planar_step_branch
    jne near begin_viewport_trim
    jmp near wallscan_timer_tail
