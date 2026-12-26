// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Adjacent sector height. See docs/BUILD-SOURCE-REFERENCES.md for sources and ABI. */
#include "bgeom.h"

/* Shared epilogue releases the search frame and returns the sector in EAX. */
#ifndef FATE_RENDER_UNIT
extern int finish_neighbor_height(int);
#pragma aux finish_neighbor_height aborts parm [eax] modify exact [eax];
#endif

int nextsectorneighborz(short sectnum, long thez, short topbottom, short direction)
{
	walltype *wal;
	long i, testz, nextz;
	short sectortouse;

	if ((long)direction == 1) nextz = 0x7fffffff; else nextz = 0x80000000;

	sectortouse = -1;

	wal = &wall[sector[sectnum].wallptr];
	i = sector[sectnum].wallnum;
	do
	{
		if (wal->nextsector >= 0)
		{
			if ((long)topbottom == 1)
			{
				testz = sector[wal->nextsector].floorz;
				if ((long)direction == 1)
				{
					if ((testz > thez) && (testz < nextz))
					{
						nextz = testz;
						sectortouse = wal->nextsector;
					}
				}
				else
				{
					if ((testz < thez) && (testz > nextz))
					{
						nextz = testz;
						sectortouse = wal->nextsector;
					}
				}
			}
			else
			{
				testz = sector[wal->nextsector].ceilingz;
				if ((long)direction == 1)
				{
					if ((testz > thez) && (testz < nextz))
					{
						nextz = testz;
						sectortouse = wal->nextsector;
					}
				}
				else
				{
					if ((testz < thez) && (testz > nextz))
					{
						nextz = testz;
						sectortouse = wal->nextsector;
					}
				}
			}
		}
		wal++;
		i--;
	} while (i != 0);

#ifdef FATE_RENDER_UNIT
	return sectortouse;
#else
	return finish_neighbor_height(sectortouse);
#endif
}
