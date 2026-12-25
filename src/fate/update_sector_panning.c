/* Animated sector surfaces, tags 18 through 29. Watcom 10.0a builds
   sector_panning.c as one unit. For 10.5, the same switch supplies the
   loop, clock setup, unsigned guard and dispatch in four register layouts.
   All helpers below are identities. None emits an instruction.

   Sector layout from Build Engine & Tools, Copyright (c) 1993-1997
   Ken Silverman. See BUILDLIC.TXT. */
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

extern long keep_edi(long);
#pragma aux keep_edi = "" parm [edi] value [edi] modify exact [];

#if defined(PAN_SETUP) || defined(PAN_GUARD)
extern long keep_eax(long);
#pragma aux keep_eax = "" parm [eax] value [eax] modify exact [];
extern short keep_dx(short);
#pragma aux keep_dx = "" parm [dx] value [dx] modify exact [];
#endif

#if defined(PAN_GUARD)
extern unsigned char keep_dl(unsigned char);
#pragma aux keep_dl = "" parm [dl] value [dl] modify exact [];
#define update_sector_panning pan_bounds
#elif defined(PAN_SETUP)
#define update_sector_panning pan_clock_setup
#elif defined(PAN_INDEX)
extern long keep_esi(long);
#pragma aux keep_esi = "" parm [esi] value [esi] modify exact [];
#define update_sector_panning pan_index
#endif

void update_sector_panning(void)
{
    short i, s, tag;
#if defined(PAN_GUARD)
    unsigned short index;
#elif defined(PAN_SETUP)
    unsigned long index;
#endif
    long slow;
    unsigned char normal, fast;

    for (i = 1; i <= pan_sector_count; i++) {
#if defined(PAN_GUARD)
        normal = actor_clock & 255;
#endif
#if defined(PAN_SETUP) || defined(PAN_GUARD)
        s = pan_sectors[keep_eax(i)];
        tag = keep_dx(sector[s].lotag - 18);
        if ((unsigned short)tag > 11) continue;
        index = (unsigned short)tag;
        slow = (keep_edi(actor_clock) >> 2) & 255;
#else
        s = pan_sectors[i];
        tag = sector[s].lotag - 18;
        slow = keep_edi((actor_clock >> 2) & 255);
#endif
#if defined(PAN_GUARD)
        fast = keep_dl(normal << 2);
#else
        normal = actor_clock & 255;
        fast = ((unsigned long)actor_clock << 2) & 255;
#endif

#if defined(PAN_SETUP) || defined(PAN_GUARD)
        switch (index) {
        default: continue;
#elif defined(PAN_INDEX)
        switch ((unsigned long)keep_esi((unsigned short)tag)) {
#else
        switch (tag) {
#endif
        case 0: sector[s].floorxpanning = slow; break;
        case 1: sector[s].floorxpanning = normal; break;
        case 2: sector[s].floorxpanning = fast; break;
        case 3: sector[s].floorypanning = slow; break;
        case 4: sector[s].floorypanning = normal; break;
        case 5: sector[s].floorypanning = fast;
            /* Fall through. Tag 23 also moves the ceiling. */
        case 6: sector[s].ceilingxpanning = (actor_clock >> 4) & 255; break;
        case 7: sector[s].ceilingxpanning = normal; break;
        case 8: sector[s].ceilingxpanning = fast; break;
        case 9: sector[s].ceilingypanning = (actor_clock >> 4) & 255; break;
        case 10: sector[s].ceilingypanning = normal; break;
        case 11: sector[s].ceilingypanning = fast; break;
        }
    }
}
