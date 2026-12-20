// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Masked portal projection and clipping from the earlier ENGINE.C.
 * See docs/BUILD-SOURCE-REFERENCES.md for the Fate build differences. */
#include "bgeom.h"
#include "scale4.h"
#include "bufbyte.h"

#define MAXTILES 4096
#define min(a,b) (((a) < (b)) ? (a) : (b))
#define max(a,b) (((a) > (b)) ? (a) : (b))

extern short maskwall[], thewall[], scan_sector[];
extern short uwall[], dwall[], uplc[], dplc[], smost[], smoststart[];
extern long xb1[], xb2[], swall[], lwall[], smostwallcnt, smostwall[];
extern char smostwalltype[];
extern unsigned char picsiz[];
extern long pow2long[], picanm[], picking_x, searchy;
extern short tilesizy[], globalshiftval, globalpicnum;
extern short searchit, searchsector, searchstat, searchwall;
extern long globalvisibility, globvis, globalposz, globalorientation;
extern long globalpal, globalshade, globalypanning, globalxpanning;
extern long globalyscale, globalzd;

extern long wallmost(short *, long, long, char);
extern void prepwall(long, walltype *);
extern long animateoffs(long, long);
extern long wallfront(long, long);
extern void maskwallscan(long, long, short *, short *, long *, long *);
extern void transmaskwallscan(long, long);
extern void settransnormal(void);
extern void settransreverse(void);

#ifndef FATE_ENGINE_UNIT
/* Release five locals before the same six-register return used by drawalls. */
extern void drop_wall_locals(void);
#pragma aux drop_wall_locals = "add esp,20" modify exact [];
extern void finish_page(void);
#pragma aux finish_page aborts modify exact [];
#endif

void drawmaskwall(short slot)
{
    long i, j, k, x, z, sectnum, z1, z2, lx, rx;
    sectortype *sec, *nsec;
    walltype *wal;

    z = maskwall[slot];
    wal = &wall[thewall[z]];
    sectnum = scan_sector[z];
    sec = &sector[sectnum];
    nsec = &sector[wal->nextsector];
    z1 = max(nsec->ceilingz, sec->ceilingz);
    z2 = min(nsec->floorz, sec->floorz);

    wallmost(uwall, z, sectnum, (char)0);
    wallmost(uplc, z, (long)wal->nextsector, (char)0);
    for (x = xb1[z]; x <= xb2[z]; x++)
        if (uplc[x] > uwall[x]) uwall[x] = uplc[x];
    wallmost(dwall, z, sectnum, (char)1);
    wallmost(dplc, z, (long)wal->nextsector, (char)1);
    for (x = xb1[z]; x <= xb2[z]; x++)
        if (dplc[x] < dwall[x]) dwall[x] = dplc[x];
    prepwall(z, wal);

    globalorientation = (long)wal->cstat;
    globalpicnum = wal->overpicnum;
    if ((globalpicnum & ~(MAXTILES-1)) != 0) globalpicnum = 0;
    globalxpanning = (long)wal->xpanning;
    globalypanning = (long)wal->ypanning;
    if (picanm[globalpicnum] & 192)
        globalpicnum += animateoffs(globalpicnum, (short)thewall[z]+16384);
    globalshade = (long)wal->shade;
    globvis = globalvisibility;
    if (sec->visibility != 0)
        globvis = mulscale4(globvis, (long)((unsigned char)(sec->visibility+16)));
    globalpal = (long)wal->pal;
    globalshiftval = (picsiz[globalpicnum] >> 4);
    if (pow2long[globalshiftval] != tilesizy[globalpicnum]) globalshiftval++;
    globalshiftval = 32-globalshiftval;
    globalyscale = (wal->yrepeat<<(globalshiftval-19));
    if ((globalorientation & 4) == 0)
        globalzd = (((globalposz-z1)*globalyscale)<<8);
    else
        globalzd = (((globalposz-z2)*globalyscale)<<8);
    globalzd += (globalypanning<<24);
    if (globalorientation & 256)
    {
        globalyscale = -globalyscale;
        globalzd = -globalzd;
    }

    /* Apply saved occluders from back to front. */
    for (i = smostwallcnt - 1; i >= 0; i--)
    {
        j = smostwall[i];
        if ((xb1[j] > xb2[z]) || (xb2[j] < xb1[z])) continue;
        if (wallfront(j, z)) continue;

        lx = max(xb1[j], xb1[z]);
        rx = min(xb2[j], xb2[z]);

        switch (smostwalltype[i])
        {
            case 0:
                if (lx <= rx)
                {
                    if ((lx == xb1[z]) && (rx == xb2[z])) goto done;
                    clearbufbyte((long)&dwall[lx], (rx-lx+1)*sizeof(dwall[0]), 0L);
                }
                break;
            case 1:
                k = smoststart[i] - xb1[j];
                for (x = lx; x <= rx; x++)
                    if (smost[k+x] > uwall[x]) uwall[x] = smost[k+x];
                break;
            case 2:
                k = smoststart[i] - xb1[j];
                for (x = lx; x <= rx; x++)
                    if (smost[k+x] < dwall[x]) dwall[x] = smost[k+x];
                break;
        }
    }

    /* Widen the signed state for the original 32-bit comparison. */
    if (((long)searchit >= 1L) && (picking_x >= xb1[z]) && (picking_x <= xb2[z]))
        if ((searchy >= uwall[picking_x]) && (searchy <= dwall[picking_x]))
        {
            searchsector = sectnum;
            searchwall = thewall[z];
            searchstat = 4;
            searchit = 1;
        }

    if ((globalorientation & 128) == 0)
        maskwallscan(xb1[z], xb2[z], uwall, dwall, swall, lwall);
    else
    {
        /* ENGINE.C repeats the test before selecting the blend table. */
        if (globalorientation & 128)
        {
            if (globalorientation & 512) settransreverse();
            else settransnormal();
        }
        transmaskwallscan(xb1[z], xb2[z]);
    }

done:
#ifdef FATE_ENGINE_UNIT
    return;
#else
    drop_wall_locals();
    finish_page();
#endif
}
