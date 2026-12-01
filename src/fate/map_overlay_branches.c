extern void map_overlay_cont_wall_sector_check(void);
#pragma aux map_overlay_cont_wall_sector_check parm [] aborts modify exact [];
void overlay_jump_wall_sector_check(void);
#pragma aux overlay_jump_wall_sector_check parm [] modify exact [];
void overlay_jump_wall_sector_check(void)
{
    map_overlay_cont_wall_sector_check();
}

extern void map_overlay_cont_wall_cursor_check(void);
#pragma aux map_overlay_cont_wall_cursor_check parm [] aborts modify exact [];
void overlay_jump_wall_cursor_check(void);
#pragma aux overlay_jump_wall_cursor_check parm [] modify exact [];
void overlay_jump_wall_cursor_check(void)
{
    map_overlay_cont_wall_cursor_check();
}

extern void map_overlay_cont_sprite_sector_check(void);
#pragma aux map_overlay_cont_sprite_sector_check parm [] aborts modify exact [];
void overlay_jump_sprite_sector_check(void);
#pragma aux overlay_jump_sprite_sector_check parm [] modify exact [];
void overlay_jump_sprite_sector_check(void)
{
    map_overlay_cont_sprite_sector_check();
}

extern void map_overlay_cont_save_sprite_cursor(void);
#pragma aux map_overlay_cont_save_sprite_cursor parm [] aborts modify exact [];
void overlay_jump_save_sprite_cursor(void);
#pragma aux overlay_jump_save_sprite_cursor parm [] modify exact [];
void overlay_jump_save_sprite_cursor(void)
{
    map_overlay_cont_save_sprite_cursor();
}

extern void map_overlay_cont_advance_sprite(void);
#pragma aux map_overlay_cont_advance_sprite parm [] aborts modify exact [];
void overlay_jump_advance_sprite(void);
#pragma aux overlay_jump_advance_sprite parm [] modify exact [];
void overlay_jump_advance_sprite(void)
{
    map_overlay_cont_advance_sprite();
}

extern void map_overlay_cont_save_and_advance_sprite(void);
#pragma aux map_overlay_cont_save_and_advance_sprite parm [] aborts modify exact [];
void overlay_jump_save_and_advance_sprite(void);
#pragma aux overlay_jump_save_and_advance_sprite parm [] modify exact [];
void overlay_jump_save_and_advance_sprite(void)
{
    map_overlay_cont_save_and_advance_sprite();
}

extern void map_overlay_cont_outer_sector_check(void);
#pragma aux map_overlay_cont_outer_sector_check parm [] aborts modify exact [];
void overlay_jump_outer_sector_check(void);
#pragma aux overlay_jump_outer_sector_check parm [] modify exact [];
void overlay_jump_outer_sector_check(void)
{
    map_overlay_cont_outer_sector_check();
}

extern void map_overlay_cont_outer_wall_check(void);
#pragma aux map_overlay_cont_outer_wall_check parm [] aborts modify exact [];
void overlay_jump_outer_wall_check(void);
#pragma aux overlay_jump_outer_wall_check parm [] modify exact [];
void overlay_jump_outer_wall_check(void)
{
    map_overlay_cont_outer_wall_check();
}

extern void map_overlay_cont_outer_wall_second_point(void);
#pragma aux map_overlay_cont_outer_wall_second_point parm [] aborts modify exact [];
void overlay_jump_outer_wall_second_point(void);
#pragma aux overlay_jump_outer_wall_second_point parm [] modify exact [];
void overlay_jump_outer_wall_second_point(void)
{
    map_overlay_cont_outer_wall_second_point();
}

extern long from_ebp(void);
#pragma aux from_ebp = "" value [ebp] modify exact [];

extern void map_overlay_cont_sprite_body(void);
#pragma aux map_overlay_cont_sprite_body parm [] aborts modify exact [];
void overlay_sprite_nonnegative(void);
#pragma aux overlay_sprite_nonnegative parm [] modify exact [];
void overlay_sprite_nonnegative(void)
{
    if (from_ebp() >= 0)
        map_overlay_cont_sprite_body();
}
