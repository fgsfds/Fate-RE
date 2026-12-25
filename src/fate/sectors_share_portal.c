// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "../engine/BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Adapted from GAME.C testneighborsectors. Walk the shorter wall list.
 * For equal counts, the original checks the second sector only. */
#include "bgeom.h"

int sectors_share_portal(short first, short second)
{
    short i, start, first_count, second_count;

    first_count = sector[first].wallnum;
    second_count = sector[second].wallnum;
    if (first_count < second_count) {
        start = sector[first].wallptr;
        for (i = first_count - 1; i >= 0; --i)
            if (wall[i + start].nextsector == second)
                return 1;
    } else {
        start = sector[second].wallptr;
        for (i = second_count - 1; i >= 0; --i)
            if (wall[i + start].nextsector == first)
                return 1;
    }
    return 0;
}
