/* Packed Build layouts: copyright (c) 1993-1997 Ken Silverman; see BUILDLIC.TXT.
   Game operations recovered from board_environment_update.asm. Only guarded
   placements enter production; unmatched wrappers and private RETs stay unlinked. */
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
    long shade;
    long collision_clear, collision_retries;
    WordHome sector_num, wall_stop, saved_hinge_angle, player, wall_start;
} PulseFrame;
#pragma pack(pop)

typedef char sector_size[sizeof(Sector) == 40 ? 1 : -1];
typedef char wall_size[sizeof(Wall) == 32 ? 1 : -1];
typedef char sprite_size[sizeof(Sprite) == 44 ? 1 : -1];
typedef char frame_size[sizeof(PulseFrame) == 40 ? 1 : -1];

extern volatile Sector board_panning_sectors[1024];
extern volatile Wall board_panning_walls[8192];
extern volatile Sprite board_panning_sprites[4096];
extern volatile long board_panning_clock;
extern volatile short board_panning_wall_x_count, board_panning_wall_y_count;
extern volatile short board_panning_sprite_count, board_panning_floor_count;
extern volatile short board_panning_wall_x_sectors[], board_panning_wall_y_walls[];
extern volatile short board_panning_sprites_to_rotate[], board_panning_floor_sectors[];

/* Each identity constrains the same actual input and output register. */
extern long panning_index(long);
#pragma aux panning_index = "" parm [edi] value [edi] modify exact [];
extern long panning_wall_index(long);
#pragma aux panning_wall_index = "" parm [esi] value [esi] modify exact [];
extern long panning_count(long);
#pragma aux panning_count = "" parm [eax] value [eax] modify exact [];
extern unsigned long panning_eax(unsigned long);
#pragma aux panning_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long panning_edx(unsigned long);
#pragma aux panning_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long panning_ebx(unsigned long);
#pragma aux panning_ebx = "" parm [ebx] value [ebx] modify exact [];
extern short panning_dx(short);
#pragma aux panning_dx = "" parm [dx] value [dx] modify exact [];
extern short panning_bx(short);
#pragma aux panning_bx = "" parm [bx] value [bx] modify exact [];
extern unsigned char panning_dl(unsigned char);
#pragma aux panning_dl = "" parm [dl] value [dl] modify exact [];
extern unsigned char panning_dh(unsigned char);
#pragma aux panning_dh = "" parm [dh] value [dh] modify exact [];
extern unsigned char panning_bl(unsigned char);
#pragma aux panning_bl = "" parm [bl] value [bl] modify exact [];

#define SECTOR_AT(bytes) \
    (*(volatile Sector *)((volatile unsigned char *)&board_panning_sectors + (bytes)))
#define WALL_AT(bytes) \
    (*(volatile Wall *)((volatile unsigned char *)&board_panning_walls + (bytes)))
#define SPRITE_AT(bytes) \
    (*(volatile Sprite *)((volatile unsigned char *)&board_panning_sprites + (bytes)))

/* The original EAX count supplies the sector spill's upper word. EBX
   already belongs to the surrounding function and retains its upper word
   when the current sector's wallnum is installed in BX. */
void update_board_wall_x(unsigned long count_carry, PulseFrame frame);
#pragma aux update_board_wall_x parm caller [ebx] [] modify exact [eax ebx edx esi edi];
void update_board_wall_x(unsigned long count_carry, volatile PulseFrame frame)
{
    long index, wall, count;
    WordHome sector, first, number;
    unsigned long sector_index, group, wall_end, wall_offset, pan;
    unsigned char value;

    for (index = panning_index(0); index < (count = panning_count(board_panning_wall_x_count));
         index = panning_index(index + 1)) {
        sector.full = count;
        sector.low = board_panning_wall_x_sectors[index];
        sector_index = panning_edx((unsigned long)sector.low);
        frame.sector_num.full = panning_eax(sector.full);
        group = panning_eax(panning_eax(sector_index << 2) + sector_index);
        first.full = sector_index;
        first.low = panning_dx(SECTOR_AT(group * 8).wallptr);
        number.full = count_carry;
        number.low = panning_bx(SECTOR_AT(group * 8).wallnum);
        count_carry = panning_ebx(number.full);
        frame.wall_start.full = panning_edx(first.full);
        wall_end = panning_edx(first.full + count_carry);
        wall = panning_wall_index(frame.wall_start.low);
        frame.wall_stop.full = wall_end;
        for (; wall < panning_count(frame.wall_stop.low); ) {
            pan = panning_eax((unsigned long)(board_panning_clock >> 2) & 255UL);
            value = panning_dl((unsigned char)pan);
            wall_offset = panning_eax((unsigned long)wall << 5);
            wall = panning_wall_index(wall + 1);
            WALL_AT(wall_offset).xpanning = value;
        }
    }
}

void update_board_wall_y(void);
#pragma aux update_board_wall_y modify exact [eax edx edi];
void update_board_wall_y(void)
{
    long index, wall;
    unsigned long wall_offset;
    unsigned char value;

    for (index = panning_index(0); index < panning_count(board_panning_wall_y_count); ) {
        value = panning_dl(*(const volatile unsigned char *)&board_panning_clock);
        wall = panning_count(board_panning_wall_y_walls[index]);
        value = panning_dl((unsigned char)~value);
        wall_offset = panning_eax((unsigned long)wall << 5);
        index = panning_index(index + 1);
        WALL_AT(wall_offset).ypanning = value;
    }
}

void update_board_sprite_angles(void);
#pragma aux update_board_sprite_angles modify exact [eax edx edi];
void update_board_sprite_angles(void)
{
    long index;
    unsigned long offset;
    unsigned char high;

    for (index = panning_index(0); index < panning_count(board_panning_sprite_count); ) {
        offset = panning_eax((unsigned long)panning_count(board_panning_sprites_to_rotate[index]) * sizeof(Sprite));
        SPRITE_AT(offset).ang += 12;
        high = panning_dh(((volatile unsigned char *)&SPRITE_AT(offset).ang)[1]);
        high = panning_dh(high & 7U);
        index = panning_index(index + 1);
        ((volatile unsigned char *)&SPRITE_AT(offset).ang)[1] = high;
    }
}

void update_board_floor_pan(void);
#pragma aux update_board_floor_pan modify exact [eax ebx edx edi];
void update_board_floor_pan(void)
{
    long index;
    unsigned long pan, sector_index, group;
    unsigned char value;

    for (index = panning_index(0); index < panning_count(board_panning_floor_count); ) {
        pan = panning_eax((unsigned long)(board_panning_clock >> 2) & 255UL);
        sector_index = panning_edx((unsigned long)board_panning_floor_sectors[index]);
        value = panning_bl((unsigned char)pan);
        group = panning_eax(panning_eax(sector_index << 2) + sector_index);
        SECTOR_AT(group * 8).floorxpanning = value;
        index = panning_index(index + 1);
        SECTOR_AT(group * 8).floorypanning = value;
    }
}

