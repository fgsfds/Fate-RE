/* Packed Build layouts: copyright (c) 1993-1997 Ken Silverman; see BUILDLIC.TXT.
   Game teleport operations recovered from board_environment_update.asm.
   Unmatched loop setup and private return remain unlinked compiler context. */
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
    unsigned long z;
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

/* Caller-cleaned by-value suffix. The owner has rotated Y at ESP+0. */
typedef struct {
    long rotation_x;
    long current_player_sector;
    long shade;
    long collision_clear, collision_retries;
    WordHome sector_num, wall_stop, saved_hinge_angle, player, wall_start;
} PulseFrame;
#pragma pack(pop)

typedef char sector_size[sizeof(Sector) == 40 ? 1 : -1];
typedef char sprite_size[sizeof(Sprite) == 44 ? 1 : -1];
typedef char frame_size[sizeof(PulseFrame) == 40 ? 1 : -1];

extern volatile short board_teleport_first_player, board_teleport_next_player[16];
extern volatile short board_teleport_player_sector[16], board_teleport_previous_player_sector[16];
extern volatile short board_teleport_board_state_62f2c[16], board_teleport_player_angle[16];
extern volatile long board_teleport_player_x[16], board_teleport_player_y[16];
extern volatile unsigned long board_teleport_player_z[16];
extern volatile Sector board_teleport_sectors[1024];
extern volatile Sprite board_teleport_sprite[4096];

/* At the real callback boundary EAX carries the board_teleport_sprite index. The callee
   saves and restores each of EBX, ECX, EDX, ESI, EDI and EBP. */
extern void sub_2e9ec(int sprite_index);
#pragma aux sub_2e9ec parm [eax] modify exact [eax];

/* Empty constraints retain each actual input in its own result register. */
extern unsigned long player_home_eax(unsigned long);
#pragma aux player_home_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long player_home_ecx(unsigned long);
#pragma aux player_home_ecx = "" parm [ecx] value [ecx] modify exact [];
extern long teleport_ecx(long);
#pragma aux teleport_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long teleport_edx(unsigned long);
#pragma aux teleport_edx = "" parm [edx] value [edx] modify exact [];
extern long teleport_ebx(long);
#pragma aux teleport_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long teleport_eax(unsigned long);
#pragma aux teleport_eax = "" parm [eax] value [eax] modify exact [];
extern short teleport_ax(short);
#pragma aux teleport_ax = "" parm [ax] value [ax] modify exact [];
extern short teleport_bx(short);
#pragma aux teleport_bx = "" parm [bx] value [bx] modify exact [];
extern unsigned long pose_z_ecx(unsigned long);
#pragma aux pose_z_ecx = "" parm [ecx] value [ecx] modify exact [];

#define PLAYER_SHORT(table, byte_index) \
    (*(volatile short *)((volatile unsigned char *)&(table) + (byte_index)))
#define SECTOR_TAG(byte_index) \
    (((volatile Sector *)((volatile unsigned char *)&board_teleport_sectors + (byte_index)))->lotag)
#define POSE(byte_index) \
    (*(volatile Sprite *)((volatile unsigned char *)&board_teleport_sprite + (byte_index)))

void update_board_teleport(unsigned long eax_carry, PulseFrame frame);
#pragma aux update_board_teleport parm caller [eax] [] modify exact [eax ebx ecx edx];
void update_board_teleport(unsigned long eax_carry, volatile PulseFrame frame)
{
    WordHome player_link;
    long player, sector, pose_player;
    unsigned long player_word, sector_group, pose_offset, shifted_z;
    short angle, dest_sector;

    /* The initial load replaces AX only and the check spills the dword.
       A following link instead preserves the current sign-extended index. */
    player_link.full = eax_carry;
    player_link.low = board_teleport_first_player;
    goto check_player;

    do {
        player = teleport_ecx((short)player_link.full);
        player_word = teleport_edx((unsigned long)player * 2);
        sector = teleport_ebx(PLAYER_SHORT(board_teleport_player_sector, player_word));
        sector_group = teleport_eax(teleport_eax((unsigned long)sector << 2) + (unsigned long)sector);
        if (SECTOR_TAG(sector_group * 8) == 10 &&
            teleport_ax(PLAYER_SHORT(board_teleport_player_sector, player_word)) !=
            PLAYER_SHORT(board_teleport_previous_player_sector, player_word)) {
            sub_2e9ec(PLAYER_SHORT(board_teleport_board_state_62f2c, player_word));
            /* Observe the post-callback board_teleport_sprite index before copying its pose. */
            pose_offset = teleport_eax((unsigned long)PLAYER_SHORT(board_teleport_board_state_62f2c, player_word) * sizeof(Sprite));
            pose_player = teleport_ebx(player);
            board_teleport_player_x[pose_player] = teleport_ecx(POSE(pose_offset).x);
            board_teleport_player_y[pose_player] = teleport_ecx(POSE(pose_offset).y);
            shifted_z = pose_z_ecx(POSE(pose_offset).z);
            board_teleport_player_z[pose_player] = shifted_z;
            angle = teleport_bx((short)POSE(pose_offset).ang);
            shifted_z = pose_z_ecx(shifted_z + 0x2000UL);
            PLAYER_SHORT(board_teleport_player_angle, player_word) = angle;
            dest_sector = teleport_bx(POSE(pose_offset).sectnum);
            POSE(pose_offset).z = shifted_z;
            PLAYER_SHORT(board_teleport_player_sector, player_word) = dest_sector;
        }

        player_link.full = teleport_eax((unsigned long)frame.player.low);
        player_link.low = board_teleport_next_player[player_link.full];
    check_player:
        frame.player.full = player_home_eax(player_link.full);
        player_link.full = player_home_ecx(frame.player.full);
    } while ((short)player_link.full >= 0);
}

