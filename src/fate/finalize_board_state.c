/* Reveal connected sectors and load their materials. */
#pragma pack(1)
typedef struct
{
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat;
    short ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    char floorpal, floorxpanning, floorypanning;
    char visibility, filler;
    short lotag, hitag, extra;
} sectortype;

typedef struct
{
    long x, y;
    short point2, nextwall, nextsector, cstat;
    short picnum, overpicnum;
    signed char shade;
    char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} walltype;
#pragma pack()

extern sectortype sector[];
extern walltype wall[];
extern short numsectors, player_sprite[], board_sector_queue[];
extern unsigned char show2dsector[], show2dwall[], show2dsprite[];
extern unsigned char automapping;
extern long waloff[];
extern void loadtile(short);

void finalize_board_state(long sector_number)
{
    long i, first, limit, next, current, head, tail;
    walltype *cursor;
    short tile;
    short start = (short)sector_number;

    if (start < 0 || start >= numsectors)
        return;

    for (i = 0; i < 128; i++)
        show2dsector[i] = 0;
    for (i = 0; i < 1024; i++)
        show2dwall[i] = 0;
    for (i = 0; i < 512; i++)
        show2dsprite[i] = 0;
    automapping = 0;

    show2dsector[start >> 3] |= 1 << (start & 7);
    board_sector_queue[0] = start;
    if ((int)sector[start].lotag == 99)
        show2dsector[start >> 3] &= ~(1 << (start & 7));

    tile = sector[start].ceilingpicnum;
    if (!waloff[tile])
        loadtile(tile);
    tile = sector[start].floorpicnum;
    if (!waloff[tile])
        loadtile(tile);

    /* The sector bitmap doubles as the visit set for the queue. */
    head = 0;
    tail = 1;
    for (; head < tail; head++) {
        current = board_sector_queue[head];
        first = sector[current].wallptr;
        limit = first + sector[current].wallnum;
        for (i = first, cursor = &wall[i]; i < limit; i++, cursor++) {
            show2dwall[i >> 3] |= 1 << (i & 7);
            if ((int)sector[current].lotag == 99 || (int)wall[i].lotag == 99)
                show2dwall[i >> 3] &= ~(1 << (i & 7));

            tile = wall[i].picnum;
            if (!waloff[tile])
                loadtile(tile);
            tile = wall[i].overpicnum;
            if ((tile & 0xfffff000UL) == 0 && !waloff[tile])
                loadtile(tile);

            next = cursor->nextsector;
            if (next >= 0 && !(show2dsector[next >> 3] & (1 << (next & 7)))) {
                show2dsector[next >> 3] |= 1 << (next & 7);
                tile = sector[next].ceilingpicnum;
                if (!waloff[tile])
                    loadtile(tile);
                tile = sector[next].floorpicnum;
                if (!waloff[tile])
                    loadtile(tile);
                board_sector_queue[tail++] = next;
            }
            /* A hidden sector clears its neighbor even for a solid
             * wall. For next == -1 the original clears bit 7 of the
             * byte before the bitmap in the flat DOS data segment. */
            if ((int)sector[current].lotag == 99)
                *(unsigned char *)((unsigned long)show2dsector + (next >> 3)) &= ~(1 << (next & 7));
        }
        /* The sprite byte uses the player index, the bit uses the wall limit. */
        show2dsprite[player_sprite[0] >> 3] |= 1 << (i & 7);
    }
}
