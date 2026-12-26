// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Tile rendering. See docs/BUILD-SOURCE-REFERENCES.md. */
extern short tilesizx[], tilesizy[];
extern long view_stack_depth, saved_tile_width[], saved_tile_height[];
extern long saved_stereo_mode[], saved_chainstat[], saved_video_backend[], saved_frameplace[];
extern long saved_window_left[], saved_window_right[], saved_window_top[], saved_window_bottom[];
extern long restored_stereo_mode, waloff[], frameplace, ylookup[];
extern unsigned char chainstat, video_backend;
extern long window_left, window_right, window_top, window_bottom;
extern short startumost[], startdmost[], saved_startumost[], saved_startdmost[];
extern void setview(long, long, long, long);
extern void setaspect(long);
extern void setvlinebpl(long);

#pragma aux copybufbyte =\
	"test cl, 1",\
	"jz skip1",\
	"movsb",\
	"skip1: shr ecx, 2",\
	"jnc skip2",\
	"movsw",\
	"skip2: rep movsd",\
	parm [esi][edi][ecx]\

#ifndef FATE_RENDER_UNIT
extern void finish_tile_view(void);
#pragma aux finish_tile_view aborts modify exact [];
#endif

void setviewtotile(short tilenume, long xsiz, long ysiz)
{
	long i, j;

	/* Save the active viewport, then switch to the transposed tile surface. */
	tilesizx[tilenume] = xsiz;
	tilesizy[tilenume] = ysiz;
	saved_tile_width[view_stack_depth] = xsiz;
	saved_tile_height[view_stack_depth] = ysiz;
	saved_stereo_mode[view_stack_depth] = restored_stereo_mode;
	restored_stereo_mode = 0;
	saved_chainstat[view_stack_depth] = chainstat;
	chainstat = 0;
	saved_video_backend[view_stack_depth] = video_backend;
	video_backend = 2;
	saved_frameplace[view_stack_depth] = frameplace;
	frameplace = waloff[tilenume];
	saved_window_left[view_stack_depth] = window_left;
	saved_window_top[view_stack_depth] = window_top;
	saved_window_right[view_stack_depth] = window_right;
	saved_window_bottom[view_stack_depth] = window_bottom;
	copybufbyte(&startumost[window_left], &saved_startumost[window_left],
	            (window_right - window_left + 1) * sizeof(saved_startumost[0]));
	copybufbyte(&startdmost[window_left], &saved_startdmost[window_left],
	            (window_right - window_left + 1) * sizeof(saved_startdmost[0]));
	setview(0, 0, ysiz - 1, xsiz - 1);
	setaspect(65536);
	j = 0;
	for (i = 0; i <= xsiz; i++) {
		ylookup[i] = j;
		j += ysiz;
	}
	setvlinebpl(ysiz);
	view_stack_depth++;
#ifdef FATE_RENDER_UNIT
	return;
#else
	finish_tile_view();
#endif
}
