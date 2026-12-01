/* Packed Build layouts: copyright (c) 1993-1997 Ken Silverman; see BUILDLIC.TXT.
   Game operations recovered from board_environment_update.asm. Private wrappers
   and unmatched operations are retained as guarded compiler context only. */
#pragma pack(push, 1)
typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat, ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    unsigned char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    unsigned char floorpal, floorxpanning, floorypanning, visibility, filler;
    short lotag, hitag, extra;
} Sector;

typedef struct {
    long x, y;
    short point2, nextwall, nextsector, cstat, picnum, overpicnum;
    signed char shade;
    unsigned char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} Wall;

typedef union {
    unsigned long full;
    short low;
} WordHome;

/* ESP+0 is the owner's rotated Y output. The private caller-cleaned
   by-value view starts at ESP+4, so it begins with rotated X. */
typedef struct {
    long rotation_x;
    long current_player_sector;
    volatile long shade;
    long collision_clear, collision_retries;
    volatile WordHome sector_num, wall_stop;
    WordHome saved_hinge_angle, player;
    volatile WordHome wall_start;
} PulseFrame;
#pragma pack(pop)

typedef char sector_size[sizeof(Sector) == 40 ? 1 : -1];
typedef char wall_size[sizeof(Wall) == 32 ? 1 : -1];
typedef char pulse_frame_size[sizeof(PulseFrame) == 40 ? 1 : -1];

/* These are mapped field bases in the same foreign sector array.
   Each access lands on an actual member of the selected packed sector. */
extern volatile unsigned char pulse_plane_sector_bytes[], pulse_plane_wall_count_bytes[];
extern volatile signed char pulse_plane_ceiling_shades[], pulse_plane_floor_shades[];
extern Wall pulse_plane_walls[];
/* All three dword inputs are the live registers at original +0x139.
   The two signed sector operands agree and identify a valid sector.
   A word write refills a register's low bits without discarding its carry. */
extern unsigned long keep_group(unsigned long);
#pragma aux keep_group = "" parm [eax] value [eax] modify exact [];
extern unsigned long keep_wall_start(unsigned long);
#pragma aux keep_wall_start = "" parm [edx] value [edx] modify exact [];
extern unsigned long keep_wall_count(unsigned long);
#pragma aux keep_wall_count = "" parm [ebx] value [ebx] modify exact [];
extern signed char keep_plane_shade(signed char);
#pragma aux keep_plane_shade = "" parm [dl] value [dl] modify exact [];
extern short keep_start_word(short);
#pragma aux keep_start_word = "" parm [dx] value [dx] modify exact [];
extern short keep_count_word(short);
#pragma aux keep_count_word = "" parm [bx] value [bx] modify exact [];
extern long keep_wall_cursor(long);
#pragma aux keep_wall_cursor = "" parm [esi] value [esi] modify exact [];
extern long keep_wall_stop(long);
#pragma aux keep_wall_stop = "" parm [eax] value [eax] modify exact [];

void update_board_pulse_walls(unsigned long, unsigned long, unsigned long, PulseFrame);
#pragma aux update_board_pulse_walls parm caller [eax] [edx] [ebx] [] modify exact [eax ebx edx esi];
void update_board_pulse_walls(unsigned long sector_copy, unsigned long sector_index,
                              unsigned long old_count, PulseFrame frame)
{
    WordHome start, count;
    unsigned long sector_group, stop;
    long wall;
    signed char shade;

    sector_group = keep_group((sector_copy << 2) + sector_index);
    shade = keep_plane_shade((signed char)frame.shade);
    pulse_plane_ceiling_shades[sector_group * 8] = shade;
    pulse_plane_floor_shades[sector_group * 8] = shade;

    /* The DX wall pointer overwrites both low bytes, including the now-dead
       plane shade. Preserve the real high halves of the two dword inputs. */
    start.full = sector_index;
    start.low = keep_start_word(*(const volatile short *)(pulse_plane_sector_bytes + sector_group * 8));
    count.full = old_count;
    count.low = keep_count_word(*(const volatile short *)(pulse_plane_wall_count_bytes + sector_group * 8));
    start.full = keep_wall_start(start.full);
    count.full = keep_wall_count(count.full);
    frame.wall_start.full = start.full;
    stop = keep_wall_start(start.full + count.full);
    wall = keep_wall_cursor(frame.wall_start.low);
    frame.wall_stop.full = stop;

    shade = keep_plane_shade((signed char)frame.shade);
    for (; wall < keep_wall_stop(frame.wall_stop.low); wall = keep_wall_cursor(wall + 1))
        pulse_plane_walls[wall].shade = shade;
}


