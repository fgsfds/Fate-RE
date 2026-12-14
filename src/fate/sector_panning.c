/* Watcom 10.0a generates both the dispatch table and the panning loop. */
typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat, ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    unsigned char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    unsigned char floorpal, floorxpanning, floorypanning;
    unsigned char visibility, filler;
    short lotag, hitag, extra;
} PanSector;
typedef char CheckPanSector[sizeof(PanSector) == 40 ? 1 : -1];

extern PanSector sector[];
extern short pan_sector_count, pan_sectors[];
extern long actor_clock;

void update_sector_panning(void)
{
    short i, s;

    for (i = 1; i <= pan_sector_count; i++) {
        s = pan_sectors[i];
        switch (sector[s].lotag) {
        case 18: sector[s].floorxpanning = (actor_clock >> 2) & 255; break;
        case 19: sector[s].floorxpanning = actor_clock & 255; break;
        case 20: sector[s].floorxpanning = ((unsigned long)actor_clock << 2) & 255; break;
        case 21: sector[s].floorypanning = (actor_clock >> 2) & 255; break;
        case 22: sector[s].floorypanning = actor_clock & 255; break;
        case 23: sector[s].floorypanning = ((unsigned long)actor_clock << 2) & 255;
            /* Fall through. Tag 23 also moves the ceiling. */
        case 24: sector[s].ceilingxpanning = (actor_clock >> 4) & 255; break;
        case 25: sector[s].ceilingxpanning = actor_clock & 255; break;
        case 26: sector[s].ceilingxpanning = ((unsigned long)actor_clock << 2) & 255; break;
        case 27: sector[s].ceilingypanning = (actor_clock >> 4) & 255; break;
        case 28: sector[s].ceilingypanning = actor_clock & 255; break;
        case 29: sector[s].ceilingypanning = ((unsigned long)actor_clock << 2) & 255; break;
        }
    }
}
