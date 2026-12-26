// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Viewport and horizon tables. See docs/BUILD-SOURCE-REFERENCES.md. */
extern unsigned char chainstat;
extern long xdimen, xdim, ydim;
extern long view_left_scaled, view_right_scaled, view_top_scaled, view_bottom_scaled;
extern long window_left, window_top, window_right, window_bottom;
extern long half_view_width, view_height, view_width_reciprocal, bytesperline, viewoffset;
extern short startumost[], startdmost[];

extern void refresh_column_angles(long);
/* Keep the call boundary when the angle table and viewport share a unit. */
#pragma aux refresh_column_angles "rebuild_view_angle_table_" modify exact [eax];
extern void setaspect(long);

#pragma aux divscale16 =\
	"mov edx, eax",\
	"sar edx, 16",\
	"shl eax, 16",\
	"idiv ebx",\
	parm nomemory [eax][ebx]\
	modify exact [eax edx]\

#pragma aux divscale32 =\
	"xor eax, eax",\
	"idiv ebx",\
	parm nomemory [edx][ebx]\
	modify exact [eax edx]\

void setview(long x1, long y1, long x2, long y2)
{
	long i, old_width;

	old_width = xdimen;
	window_left = x1; view_left_scaled = (x1<<12);
	window_top = y1; view_top_scaled = (y1<<12);
	window_right = x2; view_right_scaled = ((x2+1)<<12);
	window_bottom = y2; view_bottom_scaled = ((y2+1)<<12);

	xdimen = (x2-x1)+1; half_view_width = (xdimen>>1);
	view_width_reciprocal = divscale32(1L,xdimen);
	view_height = (y2-y1)+1;

	if (old_width != xdimen) refresh_column_angles(xdimen);
	setaspect((long)divscale16(ydim*320L,xdim*200L));

	for(i=0;i<window_left;i++) { startumost[i] = 1, startdmost[i] = 0; }
	for(i=window_left;i<=window_right;i++)
		{ startumost[i] = window_top, startdmost[i] = window_bottom+1; }
	for(i=window_right+1;i<xdim;i++) { startumost[i] = 1, startdmost[i] = 0; }

	if (chainstat != 0)
		viewoffset = window_top*(bytesperline<<2) + window_left;
	else
		viewoffset = window_top*bytesperline + window_left;
}

#pragma aux divscale28 =\
	"mov edx, eax",\
	"sar edx, 4",\
	"shl eax, 28",\
	"idiv ebx",\
	parm nomemory [eax][ebx]\
	modify exact [eax edx]\

#pragma aux scale =\
	"imul ebx",\
	"idiv ecx",\
	parm nomemory [eax][ebx][ecx]\
	modify exact [eax edx]\

#pragma aux klabs =\
	"test eax, eax",\
	"jns skipnegate",\
	"neg eax",\
	"skipnegate:",\
	parm nomemory [eax]\

extern long viewingrange, viewingrange_reciprocal;
extern long viewingrange_scaled, viewingrange_reciprocal_scaled;
extern long horizycent;
extern long *horizon_reciprocals, *horizon_aspect;
#ifndef FATE_RENDER_UNIT
extern void shared_graphics_epilogue(void);
#pragma aux shared_graphics_epilogue aborts modify exact [];
#endif

void setaspect(long daaspect)
{
	long i, denominator, old_reciprocal;

	old_reciprocal = viewingrange_reciprocal;
	viewingrange = daaspect;
	viewingrange_reciprocal = divscale32(1,viewingrange);
	viewingrange_scaled = scale(xdimen,viewingrange,320);
	viewingrange_reciprocal_scaled = scale(320,viewingrange_reciprocal,xdimen);

	if (viewingrange_reciprocal != old_reciprocal)
	{
		denominator = viewingrange_reciprocal*320;
		horizon_aspect[horizycent-1] = divscale28(131072,denominator);
		for(i=ydim*3-1;i>=0;i--)
			if (i != (horizycent-1))
			{
				horizon_reciprocals[i] = divscale28(1,i-(horizycent-1));
				horizon_aspect[i] = divscale16(klabs(horizon_reciprocals[i]),denominator);
			}
	}
#ifdef FATE_RENDER_UNIT
	return;
#else
	shared_graphics_epilogue();
#endif
}
