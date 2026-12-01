/* Packed Build wall layout: copyright (c) 1993-1997 Ken Silverman; see BUILDLIC.TXT.
   The hinge phase uses the owner's real caller-cleaned frame suffix. */
#pragma pack(push, 1)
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

typedef union {
    unsigned short word;
    unsigned char byte[2];
} AngleWord;

typedef struct {
    long rotation_x;
    long current_player_sector;
    long phase_index;
    long collision_clear, collision_retries;
    WordHome sector_num, wall_stop, saved_hinge_angle, player, wall_start;
} HingeFrame;
#pragma pack(pop)

typedef char wall_size[sizeof(Wall) == 32 ? 1 : -1];
typedef char hinge_frame_size[sizeof(HingeFrame) == 40 ? 1 : -1];

extern volatile Wall board_hinge_walls[8192];
extern volatile short board_hinge_count, board_hinge_speed[], board_hinge_current[], board_hinge_stop[], board_hinge_limit[];
extern volatile short board_hinge_sector[], board_hinge_check_point[], board_hinge_wall_links[][5];
extern volatile short board_hinge_first_player, board_hinge_next_player[16], board_hinge_player_sector[16];
extern volatile long board_hinge_player_x[16], board_hinge_player_y[16];
extern volatile long board_hinge_points_x[][8], board_hinge_points_y[][8];
extern const char board_hinge_stop_sound[];

extern unsigned long hinge_rng(void);
#pragma aux hinge_rng value [eax] modify exact [eax];
extern void hinge_sound(const char *, int, int, const volatile long *, const volatile long *, int);
#pragma aux hinge_sound parm routine [eax] [edx] [ebx] [ecx] modify exact [];
/* The pinned callback writes both outputs and returns the actual Y output
   address in EAX. Its callee-cleaned tail removes the three stack arguments. */
extern volatile long *hinge_rotate(long,long,long,long,int,volatile long *,volatile long *);
#pragma aux hinge_rotate parm routine [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];
extern int hinge_near_sector(int,int);
#pragma aux hinge_near_sector parm [eax] [edx] value [eax] modify exact [eax edx];
extern int hinge_wall_hit(long,long,int,int);
#pragma aux hinge_wall_hit parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern void hinge_register_point(volatile long *);
#pragma aux hinge_register_point parm [eax] modify exact [eax];

extern unsigned long hinge_eax(unsigned long);
#pragma aux hinge_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long hinge_ebx(unsigned long);
#pragma aux hinge_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long hinge_ecx(unsigned long);
#pragma aux hinge_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long hinge_edx(unsigned long);
#pragma aux hinge_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long hinge_esi(unsigned long);
#pragma aux hinge_esi = "" parm [esi] value [esi] modify exact [];
extern long hinge_edi(long);
#pragma aux hinge_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned short hinge_ax(unsigned short);
#pragma aux hinge_ax = "" parm [ax] value [ax] modify exact [];
extern unsigned short hinge_bx(unsigned short);
#pragma aux hinge_bx = "" parm [bx] value [bx] modify exact [];
extern unsigned short hinge_cx(unsigned short);
#pragma aux hinge_cx = "" parm [cx] value [cx] modify exact [];
extern unsigned short hinge_dx(unsigned short);
#pragma aux hinge_dx = "" parm [dx] value [dx] modify exact [];
extern unsigned short hinge_si(unsigned short);
#pragma aux hinge_si = "" parm [si] value [si] modify exact [];
extern unsigned char hinge_ah(unsigned char);
#pragma aux hinge_ah = "" parm [ah] value [ah] modify exact [];
extern unsigned char hinge_dh(unsigned char);
#pragma aux hinge_dh = "" parm [dh] value [dh] modify exact [];

#define SHORT_AT(table, bytes) (*(volatile short *)((volatile unsigned char *)&(table) + (bytes)))
#define WALL_AT(bytes) (*(volatile Wall *)((volatile unsigned char *)&board_hinge_walls + (bytes)))

#define ROTATE_WALLS() \
    for (point = (long)hinge_esi(1); point <= 3; point = (long)hinge_esi(point + 1)) { \
        group = hinge_ebx(hinge_eax((unsigned long)index << 2) + (unsigned long)index); \
        wall = (long)hinge_eax(SHORT_AT(board_hinge_wall_links, group * 2 + (unsigned long)point * 2)); \
        target = &WALL_AT((unsigned long)wall << 5); \
        angle = SHORT_AT(board_hinge_current, index_bytes); \
        y = board_hinge_points_y[index][point]; \
        x = board_hinge_points_x[index][point]; \
        pivot_y = board_hinge_points_y[index][0]; \
        pivot_x = board_hinge_points_x[index][0]; \
        last_y = hinge_rotate(pivot_x,pivot_y,x,y,(int)angle,&target->x,&target->y); \
    }

#define STOP_SOUND() \
    hinge_sound(board_hinge_stop_sound, (int)(0xf00UL + (hinge_rng() & 0x1ffUL)), \
                0x100, &board_hinge_points_x[index][0], &board_hinge_points_y[index][0], 0)

void update_board_hinges(HingeFrame frame);
#pragma aux update_board_hinges parm caller [] modify exact [eax ebx ecx edx esi edi];
void update_board_hinges(volatile HingeFrame frame)
{
    long index, wall, angle, player, point, first;
    long x, y, pivot_x, pivot_y;
    unsigned long index_bytes, group, player_bits, wall_bytes, link_bytes;
    unsigned short current, stop, limit, player_sector;
    AngleWord masked;
    WordHome saved, link;
    volatile Wall *target;
    volatile long *last_y;

    for (index = hinge_edi(0); index < (long)hinge_eax(board_hinge_count);
         index = hinge_edi(index + 1)) {
        index_bytes = hinge_eax((unsigned long)index * 2);
        if (SHORT_AT(board_hinge_speed,index_bytes) != 0) {
            saved.full = index_bytes;
            saved.low = (short)hinge_ax(SHORT_AT(board_hinge_current,index_bytes));
            frame.saved_hinge_angle.full = hinge_eax(saved.full);
            for (frame.phase_index = 0; frame.phase_index < 12; ++frame.phase_index) {
                index_bytes = hinge_esi((unsigned long)index * 2);
                masked.word = hinge_ax(SHORT_AT(board_hinge_current,index_bytes));
                masked.word = hinge_ax(masked.word + (unsigned short)SHORT_AT(board_hinge_speed,index_bytes));
                masked.byte[1] = hinge_ah(masked.byte[1] & 7U);
                stop = hinge_bx(SHORT_AT(board_hinge_stop,index_bytes));
                SHORT_AT(board_hinge_current,index_bytes) = masked.word;
                if (masked.word == stop) {
                    STOP_SOUND();
                    SHORT_AT(board_hinge_speed,index_bytes) = (short)hinge_cx(0);
                }
                index_bytes = hinge_eax((unsigned long)index * 2);
                current = hinge_dx(SHORT_AT(board_hinge_current,index_bytes));
                limit = hinge_si(SHORT_AT(board_hinge_limit,index_bytes));
                if (current == limit)
                    SHORT_AT(board_hinge_speed,index_bytes) = (short)hinge_dx(current ^ limit);
            }

            index_bytes = hinge_edx((unsigned long)index * 2);
            ROTATE_WALLS()
            if (SHORT_AT(board_hinge_speed,index_bytes) != 0) {
                link.full = (unsigned long)last_y;
                link.low = (short)hinge_ax(board_hinge_first_player);
                frame.player.full = hinge_eax(link.full);
                for (;;) {
                    player_bits = hinge_esi(frame.player.full);
                    if ((short)player_bits < 0)
                        break;
                    player = (long)hinge_eax((short)player_bits);
                    index_bytes = hinge_edx((unsigned long)index * 2);
                    player = (long)hinge_eax((unsigned long)player * 2);
                    limit = hinge_cx(SHORT_AT(board_hinge_sector,index_bytes));
                    player_sector = hinge_bx(SHORT_AT(board_hinge_player_sector,(unsigned long)player));
                    if (player_sector == limit || hinge_near_sector((short)player_sector,(short)limit) == 1) {
                        frame.collision_retries = 256;
                        do {
                            frame.collision_clear = 1;
                            first = board_hinge_check_point[index] > 0;
                            for (point = (long)hinge_esi(first + 3); point >= first;
                                 point = (long)hinge_esi(point - 1)) {
                                wall = board_hinge_wall_links[index][point];
                                player = (long)hinge_eax(frame.player.low);
                                y = (long)hinge_edx(board_hinge_player_y[player]);
                                x = (long)hinge_eax(board_hinge_player_x[player]);
                                if (hinge_wall_hit(x,y,(int)wall,128)) {
                                    frame.collision_clear = 0;
                                    break;
                                }
                            }
                            if (frame.collision_clear != 0)
                                break;

                            group = hinge_edx(frame.collision_retries);
                            index_bytes = hinge_eax((unsigned long)index * 2);
                            if (group == 256) {
                                current = hinge_dx(SHORT_AT(board_hinge_speed,index_bytes));
                                SHORT_AT(board_hinge_speed,index_bytes) = (short)hinge_dx(0U-current);
                                masked.word = (unsigned short)hinge_edx(frame.saved_hinge_angle.full);
                            } else {
                                masked.word = hinge_dx(SHORT_AT(board_hinge_current,index_bytes));
                                masked.word = hinge_dx(masked.word - (unsigned short)SHORT_AT(board_hinge_speed,index_bytes));
                                masked.byte[1] = hinge_dh(masked.byte[1] & 7U);
                            }
                            SHORT_AT(board_hinge_current,index_bytes) = masked.word;
                            ROTATE_WALLS()
                            current = hinge_ax(board_hinge_current[index]);
                            if (current == (unsigned short)board_hinge_stop[index]) {
                                STOP_SOUND();
                                board_hinge_speed[index] = (short)hinge_dx(0);
                                break;
                            }
                            limit = hinge_si(board_hinge_limit[index]);
                            if (current == limit) {
                                board_hinge_speed[index] = (short)hinge_ax(current ^ limit);
                                break;
                            }
                            --frame.collision_retries;
                        } while (!frame.collision_clear && frame.collision_retries > 0);
                    }
                    link.full = hinge_eax((unsigned long)frame.player.low);
                    link.low = (short)hinge_ax(board_hinge_next_player[link.full]);
                    frame.player.full = hinge_eax(link.full);
                }
            }
        }

        if (board_hinge_speed[index] == 0) {
            for (frame.phase_index = 1; frame.phase_index <= 3; ) {
                group = hinge_eax((unsigned long)index << 2);
                point = (long)hinge_edx(frame.phase_index);
                group = hinge_eax(group + (unsigned long)index);
                link_bytes = hinge_edx((unsigned long)point * 2);
                group = hinge_eax(group * 2);
                link_bytes = hinge_edx(link_bytes + group);

                wall = (long)hinge_eax(SHORT_AT(board_hinge_wall_links,link_bytes));
                wall_bytes = hinge_eax((unsigned long)wall << 5);
                hinge_register_point(&WALL_AT(wall_bytes).x);
                /* The callback can affect the list, so reload the wall index. */
                wall = (long)hinge_eax(SHORT_AT(board_hinge_wall_links,link_bytes));
                wall_bytes = hinge_eax((unsigned long)wall << 5);
                point = (long)hinge_edx(frame.phase_index);
                hinge_register_point(&WALL_AT(wall_bytes).y);
                frame.phase_index = point + 1;
            }
        }
    }
}
