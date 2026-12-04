/* Packed Build layouts: copyright (c) 1993-1997 Ken Silverman; see BUILDLIC.TXT.
   Moving-sector operations recovered from board_environment_update.asm.
   Private wrappers and unmatched code remain guarded, unlinked context. */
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

typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum;
    unsigned short ang;
    short owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;

typedef union {
    unsigned long full;
    short low;
} WordHome;

/* The actual caller-cleaned by-value suffix begins at owner ESP+4. */
typedef struct {
    long rotation_x;
    long current_player_sector;
    long wall_cursor;
    long collision_clear, collision_retries;
    WordHome sector_num, wall_stop, saved_hinge_angle, player, wall_start;
} PulseFrame;
#pragma pack(pop)

typedef char sector_size[sizeof(Sector) == 40 ? 1 : -1];
typedef char wall_size[sizeof(Wall) == 32 ? 1 : -1];
typedef char sprite_size[sizeof(Sprite) == 44 ? 1 : -1];
typedef char frame_size[sizeof(PulseFrame) == 40 ? 1 : -1];

extern volatile Sector board_moving_sectors[1024];
extern volatile Wall board_moving_walls[8192];
extern volatile Sprite board_moving_sprites[4096];
extern volatile long board_moving_actor_clock;
extern volatile short board_moving_count, board_moving_sector_list[];
extern volatile short board_moving_dx[], board_moving_dy[];
extern volatile long board_moving_floor_base[], board_moving_min_x[], board_moving_max_x[];
extern volatile long board_moving_min_y[], board_moving_max_y[];
extern volatile short board_moving_sine[2048];
extern volatile short board_moving_first_player, board_moving_next_player[16], board_moving_player_sector[16];
extern volatile short board_moving_player_sprite[16], board_moving_player_angle[16];
extern volatile long board_moving_player_x[16], board_moving_player_y[16], board_moving_player_z[16];

/* The original wall loop keeps the board cursor and next wall across
   dragpoint. The player loop keeps its ESI word offset across setsprite. */
extern void moving_dragpoint(int wall, long x, long y);
#pragma aux moving_dragpoint parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int moving_set_sprite(int sprite, long x, long y, long z);
#pragma aux moving_set_sprite parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];

/* Each empty auxiliary constrains only its actual input and output. */
extern unsigned long moving_eax(unsigned long);
#pragma aux moving_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long moving_ebx(unsigned long);
#pragma aux moving_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long moving_ecx(unsigned long);
#pragma aux moving_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long moving_edx(unsigned long);
#pragma aux moving_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long moving_esi(unsigned long);
#pragma aux moving_esi = "" parm [esi] value [esi] modify exact [];
extern long moving_edi(long);
#pragma aux moving_edi = "" parm [edi] value [edi] modify exact [];
extern short moving_ax(short);
#pragma aux moving_ax = "" parm [ax] value [ax] modify exact [];
extern short moving_bx(short);
#pragma aux moving_bx = "" parm [bx] value [bx] modify exact [];
extern short moving_si(short);
#pragma aux moving_si = "" parm [si] value [si] modify exact [];
extern short moving_angle_dx(short);
#pragma aux moving_angle_dx = "" parm [dx] value [dx] modify exact [];

#define ADD32(a, b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define SHORT_AT(array, bytes) \
    (*(volatile short *)((volatile unsigned char *)&(array) + (bytes)))
#define SECTOR_AT(bytes) \
    (*(volatile Sector *)((volatile unsigned char *)&board_moving_sectors + (bytes)))
#define WALL_AT(bytes) \
    (*(volatile Wall *)((volatile unsigned char *)&board_moving_walls + (bytes)))
#define SPRITE_AT(bytes) \
    (*(volatile Sprite *)((volatile unsigned char *)&board_moving_sprites + (bytes)))

void update_board_moving_sectors(unsigned long esi_carry, PulseFrame frame);
#pragma aux update_board_moving_sectors parm caller [esi] [] modify exact [eax ebx ecx edx esi edi];
void update_board_moving_sectors(unsigned long esi_carry, volatile PulseFrame frame)
{
    long index, count, wall, x, y, z, dx, dy, limit, wave;
    long player, destination, next_wall;
    unsigned long index_bytes, wall_bytes, sector_bytes, sector_index, group;
    unsigned long player_bytes, angle;
    WordHome sector, first, width, link;

    for (index = moving_edi(0); index < (count = (long)moving_eax(board_moving_count));
         index = moving_edi(index + 1)) {
        index_bytes = moving_edx((unsigned long)index * 2);
        sector.full = count;
        sector.low = moving_ax(SHORT_AT(board_moving_sector_list, index_bytes));
        sector_index = moving_ebx((unsigned long)sector.low);
        frame.sector_num.full = moving_eax(sector.full);
        group = moving_eax(moving_eax(sector_index << 2) + sector_index);
        first.full = sector_index;
        first.low = moving_bx(SECTOR_AT(group * 8).wallptr);
        width.full = esi_carry;
        width.low = moving_si(SECTOR_AT(group * 8).wallnum);
        frame.wall_start.full = moving_ebx(first.full);
        group = moving_ebx(first.full + moving_esi(width.full));
        wall = (long)moving_eax(frame.wall_start.low);
        frame.wall_stop.full = group;

        wall_bytes = moving_eax((unsigned long)wall << 5);
        dx = (long)moving_ebx(SHORT_AT(board_moving_dx, index_bytes));
        x = (long)moving_esi(WALL_AT(wall_bytes).x);
        limit = board_moving_min_x[index];
        if ((long)moving_ebx(ADD32(dx, x)) < limit)
            SHORT_AT(board_moving_dx, index_bytes) = 16;

        wall = (long)moving_edx(frame.wall_start.low);
        index_bytes = moving_eax((unsigned long)index * 2);
        wall_bytes = moving_edx((unsigned long)wall << 5);
        dy = (long)moving_ebx(SHORT_AT(board_moving_dy, index_bytes));
        y = (long)moving_ecx(WALL_AT(wall_bytes).y);
        limit = (long)moving_esi(board_moving_min_y[index]);
        if ((long)moving_ebx(ADD32(dy, y)) < limit)
            SHORT_AT(board_moving_dy, index_bytes) = 16;

        wall = (long)moving_edx(frame.wall_start.low);
        index_bytes = moving_eax((unsigned long)index * 2);
        wall_bytes = moving_edx((unsigned long)wall << 5);
        dx = (long)moving_ebx(SHORT_AT(board_moving_dx, index_bytes));
        x = WALL_AT(wall_bytes).x;
        limit = (long)moving_ecx(board_moving_max_x[index]);
        if ((long)moving_ebx(ADD32(dx, x)) > limit)
            SHORT_AT(board_moving_dx, index_bytes) = -16;

        wall = (long)moving_edx(frame.wall_start.low);
        index_bytes = moving_eax((unsigned long)index * 2);
        wall_bytes = moving_edx((unsigned long)wall << 5);
        dy = (long)moving_ebx(SHORT_AT(board_moving_dy, index_bytes));
        y = (long)moving_esi(WALL_AT(wall_bytes).y);
        limit = board_moving_max_y[index];
        if ((long)moving_ebx(ADD32(dy, y)) > limit)
            SHORT_AT(board_moving_dy, index_bytes) = -16;

        frame.wall_cursor = (long)moving_eax(frame.wall_start.low);
        for (;;) {
            limit = (long)moving_eax(frame.wall_stop.low);
            wall = (long)moving_edx(frame.wall_cursor);
            if (wall >= limit)
                break;
            next_wall = frame.wall_cursor;
            wall_bytes = moving_edx((unsigned long)wall << 5);
            dy = (long)moving_ebx(board_moving_dy[index]);
            dx = (long)moving_eax(board_moving_dx[index]);
            y = (long)moving_esi(WALL_AT(wall_bytes).y);
            x = (long)moving_edx(WALL_AT(wall_bytes).x);
            y = (long)moving_ebx(ADD32(dy, y));
            x = (long)moving_edx(ADD32(x, dx));
            wall = (long)moving_eax(frame.wall_cursor);
            moving_dragpoint((int)wall, x, y);
            frame.wall_cursor = ADD32(next_wall, 1);
        }

        sector_index = moving_edx((unsigned long)frame.sector_num.low);
        group = moving_edx(moving_eax(sector_index << 2) + sector_index);
        angle = moving_eax(((unsigned long)board_moving_actor_clock << 4) & 2047UL);
        z = (long)moving_ecx(board_moving_floor_base[index]);
        wave = (long)moving_ebx(board_moving_sine[angle]);
        sector_bytes = moving_edx(group << 3);
        wave = (long)moving_ebx(wave >> 3);
        link.full = angle;
        link.low = moving_ax(board_moving_first_player);
        z = (long)moving_ebx(ADD32(wave, z));
        frame.player.full = moving_eax(link.full);
        SECTOR_AT(sector_bytes).floorz = z;

        for (;;) {
            esi_carry = moving_esi(frame.player.full);
            if ((short)esi_carry < 0)
                break;
            player = (long)moving_eax((short)esi_carry);
            player_bytes = moving_esi((unsigned long)player * 2);
            sector.full = moving_ebx(frame.sector_num.full);
            if (sector.low == SHORT_AT(board_moving_player_sector, player_bytes)) {
                dx = (long)moving_ebx(board_moving_dx[index]);
                dy = (long)moving_edx(board_moving_dy[index]);
                y = board_moving_player_y[player];
                x = (long)moving_ecx(board_moving_player_x[player]);
                y = ADD32(y, dy);
                x = (long)moving_ecx(ADD32(x, dx));
                board_moving_player_x[player] = x;
                board_moving_player_y[player] = y;
                z = (long)moving_ecx(board_moving_player_z[player]);
                x = (long)moving_edx(board_moving_player_x[player]);
                z = (long)moving_ecx(ADD32(z, 0x2000));
                destination = (int)moving_eax(SHORT_AT(board_moving_player_sprite, player_bytes));
                (void)moving_set_sprite((int)destination, x, y, z);
                /* Re-read the sprite and angle after the actual call. */
                destination = (int)moving_eax(SHORT_AT(board_moving_player_sprite, player_bytes));
                angle = moving_eax((unsigned long)destination * sizeof(Sprite));
                SPRITE_AT(angle).ang =
                    (unsigned short)moving_angle_dx(SHORT_AT(board_moving_player_angle, player_bytes));
            }
            link.full = moving_eax((unsigned long)frame.player.low);
            link.low = moving_ax(board_moving_next_player[link.full]);
            frame.player.full = moving_eax(link.full);
        }
    }
}
