/* Caller-side declaration for the Build renderer. The overlay passes the
 * complete tile and sign-extended shade in dword slots. The renderer reads
 * their low word and low byte, respectively. */
extern void overlay_sprite(unsigned long x, unsigned long y, long zoom, short angle, long tile,
                           int shade, unsigned char palette, unsigned char flags,
                           long left, long top, long right, long bottom);
#pragma aux overlay_sprite "rotatesprite_" modify exact [eax edx ebx ecx];
extern short sintable[];
extern long window_left, window_top, window_right, window_bottom;
extern long weapon_bob_angle, weapon_bob_limit, weapon_bob_scale;
extern unsigned char weapon_idle;

/* Shade setup also places the horizontal origin in ECX. */
extern int hold_shade_and_x(int, int);
#pragma aux hold_shade_and_x = parm [eax] [ecx] value [eax] modify exact [];

void draw_weapon_overlay(long tile, int unused, int movement, int running, int x, int y);
#pragma aux draw_weapon_overlay parm routine [eax] [edx] [ebx] [ecx] modify exact [eax edx ebx ecx];
void draw_weapon_overlay(long tile, int unused, int movement, int running, int x, int y)
{
    volatile signed char shade = -64;
    unsigned long bob;
    long wave;

    if (running)
        weapon_bob_limit = 144;
    else
        weapon_bob_limit = 64;
    weapon_idle = !movement;

    /* Match the low 32 bits of the bob product and the 16.16 origins. */
    wave = sintable[weapon_bob_angle & 2047];
    bob = (unsigned long)weapon_bob_scale * (wave >> 11);
    overlay_sprite(((weapon_bob_angle >> 8) + (unsigned long)x - 16) << 16,
                   (bob + y + 9) << 16, 65536L, 0,
                   tile, hold_shade_and_x(shade, x), 0, 18,
                   window_left, window_top, window_right, window_bottom);
}
