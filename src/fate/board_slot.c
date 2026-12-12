/* Copy the player state to one of the 16 board slots. Slot one aliases
 * several source fields. Preserve the original load and store order. */
typedef unsigned long BoardWord;
extern volatile short player_sector, player_angle;
extern volatile BoardWord player_x, player_y, player_z, player_horizon, board_state_5ae1c;
extern volatile short board_state_62f2a[], board_state_6308a[], board_state_5acfa[];
extern volatile short board_state_5acda[], board_state_209fa[];
extern volatile BoardWord board_state_5ad98[], board_state_5ad58[], board_state_62ed8[];
extern volatile BoardWord board_state_2caa8[], board_state_2cae8[], board_state_5ad18[];
extern volatile BoardWord board_state_2ca28[], board_state_2ca68[], board_state_2cb28[];

/* Register constraints only. The surrounding loop holds the index in ECX
 * and the empty sprite sentinel in ESI or EDI. */
extern BoardWord in_ebx(BoardWord), in_edx(BoardWord);
extern short in_ax(short), in_bx(short);
#pragma aux in_ebx = parm [ebx] value [ebx] modify exact [];
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
#pragma aux in_ax = parm [ax] value [ax] modify exact [];
#pragma aux in_bx = parm [bx] value [bx] modify exact [];

#ifdef NUMBERED
#pragma aux copy_board_slot "numbered_slot_" parm [ecx] [edi] modify exact [eax ebx ecx edx]
#else
#pragma aux copy_board_slot "destination_slot_" parm [ecx] [esi] modify exact [eax ebx ecx edx]
#endif
void copy_board_slot(int index, int empty)
{
    BoardWord x, y, z, horizon, extra, zero;
    short angle, saved_angle, sector;

    ++index;
    x = in_edx(player_x);
    angle = in_bx(player_angle);
    board_state_62f2a[index] = empty;
    board_state_5ad98[index] = x;
    board_state_6308a[index] = angle;
    y = in_edx(player_y);
    sector = in_bx(player_sector);
    saved_angle = in_ax(player_angle);
    board_state_5acfa[index] = sector;
    board_state_5acda[index] = sector;
    zero = in_ebx(0);
    board_state_5ad58[index] = y;
    board_state_62ed8[index] = zero;

    x = in_ebx(player_x);
    board_state_209fa[index] = saved_angle;
    board_state_2caa8[index] = x;
    y = in_ebx(player_y);
    z = in_edx(player_z);
    board_state_2cae8[index] = y;
    horizon = in_ebx(player_horizon);
    board_state_5ad18[index] = z;
    board_state_2ca28[index] = horizon;
    extra = in_ebx(board_state_5ae1c);
    board_state_2ca68[index] = z;
    board_state_2cb28[index] = extra;
}
