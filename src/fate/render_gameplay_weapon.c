/* Stage the live player input and signed sector shade for the weapon overlay. */
#pragma pack(push,1)
typedef struct {
    signed char forward, side, turn;
    unsigned short buttons;
} RenderWeaponInput;
#pragma pack(pop)
typedef struct {
    unsigned char before_floor_shade[28];
    signed char floor_shade;
    unsigned char after_floor_shade[11];
} RenderWeaponSector;
typedef char weapon_input_stride[sizeof(RenderWeaponInput)==5 ? 1 : -1];
typedef char weapon_sector_stride[sizeof(RenderWeaponSector)==40 ? 1 : -1];
extern volatile short weapon_tile, weapon_x_offset, weapon_y_offset, listener_index;
extern volatile short player_sector[16];
extern volatile RenderWeaponInput weapon_input[16];
extern volatile RenderWeaponSector weapon_sectors[];
extern void draw_weapon_overlay(long tile, int shade, int movement, int running, int x, int y);
#pragma aux draw_weapon_overlay parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];
extern long weapon_eax(long), weapon_edx(long), weapon_ebx(long), weapon_ecx(long), weapon_esi(long);
#pragma aux weapon_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux weapon_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux weapon_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux weapon_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux weapon_esi = "" parm [esi] value [esi] modify exact [];

void render_gameplay_weapon(void);
#pragma aux render_gameplay_weapon modify exact [eax ebx ecx edx esi];
void render_gameplay_weapon(void)
{
    long y,x,listener,forward,turn,sector,side,movement,shade,tile;
    short buttons;
    if (weapon_tile == 0) return;
    y=weapon_y_offset;
    x=weapon_x_offset;
    listener=weapon_edx(listener_index);
    buttons=(short)(weapon_input[listener].buttons & 256U);
    forward=weapon_esi(weapon_input[listener].forward);
    buttons=(short)weapon_ecx((short)buttons);
    turn=weapon_ebx(weapon_input[listener].turn);
    sector=weapon_edx(player_sector[listener]);
    forward=weapon_esi(forward|turn);
    side=weapon_ebx(weapon_input[listener].side);
    movement=weapon_ebx(side|forward);
    shade=weapon_edx(weapon_sectors[sector].floor_shade);
    tile=weapon_eax(weapon_tile);
    draw_weapon_overlay(tile,shade,movement,buttons,x,y);
}
