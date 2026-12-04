/* Packed Build layouts: copyright (c) 1993-1997 Ken Silverman; see BUILDLIC.TXT.
   Game pulse logic restored from board_environment_update.asm. Only the verified
   sector/shade and wall-loop sections are linked from this compiler context. */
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
    long full;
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

extern Sector sectors[];
extern Wall walls[];
extern short board_state_1ccac[], board_state_7dece;
extern long actor_clock;

/* These identities declare the live loop cursors and comparison input. */
extern long pulse_index(long);
#pragma aux pulse_index = "" parm [edi] value [edi] modify exact [];
extern long pulse_wall(long);
#pragma aux pulse_wall = "" parm [esi] value [esi] modify exact [];
extern long pulse_end(long);
#pragma aux pulse_end = "" parm [eax] value [eax] modify exact [];

/* Carry the original arithmetic and sector values in their real registers. */
extern long pulse_reflection_input(long);
#pragma aux pulse_reflection_input = "" parm [ebx] value [ebx] modify exact [];
extern long pulse_sector_index(long);
#pragma aux pulse_sector_index = "" parm [edx] value [edx] modify exact [];

void update_board_pulse(PulseFrame frame);
#pragma aux update_board_pulse parm caller [] modify exact [eax ebx edx esi edi];
void update_board_pulse(PulseFrame frame)
{
    long index, wall, shade, sector, count;
    WordHome sector_word;
    signed char shade_byte;

    for (index = pulse_index(0); index < (count = pulse_end(board_state_7dece)); index = pulse_index(index + 1)) {
        /* The successful loop check left this actual count in EAX. */
        sector_word.full = count;
        sector_word.low = board_state_1ccac[index];
        frame.sector_num.full = pulse_end(sector_word.full);
        shade = (actor_clock & 127) >> 2;
        frame.shade = shade;
        if (shade >= 16) {
            long peak = pulse_end(31);
            frame.shade = peak - pulse_reflection_input(frame.shade);
        }

        sector = pulse_sector_index(frame.sector_num.low);
        shade_byte = (signed char)frame.shade;
        sectors[sector].ceilingshade = shade_byte;
        sectors[sector].floorshade = shade_byte;
        frame.wall_start.full = sectors[sector].wallptr;
        frame.wall_stop.full = frame.wall_start.low + sectors[sector].wallnum;
        shade_byte = (signed char)frame.shade;
        for (wall = pulse_wall(frame.wall_start.low); wall < pulse_end(frame.wall_stop.low); wall = pulse_wall(wall + 1))
            walls[wall].shade = shade_byte;
    }
}

