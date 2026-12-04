/* Masked-wall picking checks. Bounds offsets refer to the original arrays.
 * Only the checks link. The existing frame supplies the selected sector
 * and scan index for the retained result stores. */
extern short picking_state, selected_sector, selected_wall, selected_kind;
extern const long picking_x, picking_y;
extern const long left_bound[], right_bound[];
extern const short upper_bound[], lower_bound[], scan_wall[];
extern int pick_x_register(int);
#pragma aux pick_x_register = "" parm [eax] value [eax] modify exact [];
extern int pick_upper_register(int);
#pragma aux pick_upper_register = "" parm [edx] value [edx] modify exact [];
extern int pick_y_register(int);
#pragma aux pick_y_register = "" parm [esi] value [esi] modify exact [];
#pragma aux masked_wall_pick_registers parm [ebx] [edx] [ecx];

void masked_wall_pick_registers(unsigned bounds_offset, unsigned scan, short sector)
{
    int x, y;
    if (pick_x_register(picking_state) < 1)
        return;
    x = picking_x;
    if (x < *(const long *)((const char *)&left_bound + bounds_offset)
            || x > *(const long *)((const char *)&right_bound + bounds_offset))
        return;
    x = pick_x_register(x * 2);
    y = pick_y_register(picking_y);
    if (pick_upper_register(*(const short *)((const char *)&upper_bound + x)) > y
            || *(const short *)((const char *)&lower_bound + x) < y)
        return;
    selected_sector = sector;
    selected_wall = scan_wall[scan];
    selected_kind = 4;
    picking_state = 1;
}
