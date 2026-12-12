/* Resolve a teleporter group destination and position the player within its sector. */
#pragma pack(1)
typedef struct {
    short first_wall, wall_count;
    long ceiling, floor;
    char rest[24];
    short hitag, extra;
} TeleportSector;
typedef struct {
    long x, y;
    short point2, next_wall, next_sector;
    char rest[18];
} TeleportWall;
#pragma pack()

typedef char CheckTeleportSector[sizeof(TeleportSector) == 40 ? 1 : -1];
typedef char CheckTeleportWall[sizeof(TeleportWall) == 32 ? 1 : -1];

extern TeleportSector sector[];
extern TeleportWall wall[];
extern short teleport_sectors[], teleport_count;
extern const char teleport_sound_name[];
extern void updatesector(long, long, short *);
extern int getangle(long, long);
extern int krand(void);
extern void play_positioned_sound(const char *, int, int, long *, long *, int);

void resolve_teleport_destination(long *x, long *y, long *z, short *angle, short *room)
{
    int slot, tag;
    long src_x, src_y, cx, cy;
    short first, end, i;
    int count;

    src_x = *x;
    src_y = *y;
    /* Select the next teleporter with the same low-byte sector tag. */
    for (slot = 0; slot < teleport_count; ++slot) {
        if (teleport_sectors[slot] == *room) {
            tag = sector[*room].hitag & 255;
            do {
                if (++slot >= teleport_count)
                    slot = 0;
            } while ((sector[teleport_sectors[slot]].hitag & 255) != tag);
            *room = teleport_sectors[slot];
            break;
        }
    }

    /* If no wall links to another sector, slot keeps the search index. */
    first = sector[*room].first_wall;
    end = first + sector[*room].wall_count;
    cy = cx = 0;
    /* Add coordinates modulo 2^32, then divide each signed sum. */
    for (i = first; i < end; ++i) {
        cx = (long)((unsigned long)cx + wall[i].x);
        cy = (long)((unsigned long)cy + wall[i].y);
        if (wall[i].next_sector >= 0)
            slot = i;
    }
    count = end - first;
    *x = cx / count;
    *y = cy / count;
    *z = (long)((unsigned long)sector[*room].floor - 8192UL);
    updatesector(*x, *y, room);

    /* Aim at the linked wall midpoint, then play sounds at both positions. */
    cx = (long)((unsigned long)wall[slot].x + wall[wall[slot].point2].x) >> 1;
    cy = (long)((unsigned long)wall[slot].y + wall[wall[slot].point2].y) >> 1;
    *angle = (short)getangle((long)((unsigned long)cx - *x), (long)((unsigned long)cy - *y));
    play_positioned_sound(teleport_sound_name, (krand() & 127) + 0xbc0, 0xc0, &src_x, &src_y, 0);
    play_positioned_sound(teleport_sound_name, (krand() & 127) + 0xfc0, 0x100, x, y, 0);
}
