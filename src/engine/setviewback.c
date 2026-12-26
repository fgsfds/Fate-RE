// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Tile rendering. See docs/BUILD-SOURCE-REFERENCES.md. */
extern long view_stack_depth, saved_tile_width[];
extern long saved_stereo_mode[], saved_chainstat[], saved_video_backend[], saved_frameplace[];
extern long saved_window_left[], saved_window_right[], saved_window_top[], saved_window_bottom[];
extern long restored_stereo_mode, frameplace, ylookup[], bytesperline;
extern unsigned char chainstat, video_backend;
extern long window_left, window_right;
extern short startumost[], startdmost[], saved_startumost[], saved_startdmost[];
extern void setview(long, long, long, long);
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

#define max(a,b) ((a)>(b)?(a):(b))
#ifndef FATE_RENDER_UNIT
extern void finish_restored_view(void);
#pragma aux finish_restored_view aborts modify exact [];
#endif

void setviewback(void)
{
	long i, j, k;

	if (view_stack_depth <= 0) goto done;
	view_stack_depth--;

	setview(saved_window_left[view_stack_depth], saved_window_top[view_stack_depth],
	        saved_window_right[view_stack_depth], saved_window_bottom[view_stack_depth]);
	copybufbyte(&saved_startumost[window_left], &startumost[window_left],
	            (window_right - window_left + 1) * sizeof(startumost[0]));
	copybufbyte(&saved_startdmost[window_left], &startdmost[window_left],
	            (window_right - window_left + 1) * sizeof(startdmost[0]));
	restored_stereo_mode = saved_stereo_mode[view_stack_depth];
	chainstat = saved_chainstat[view_stack_depth];
	video_backend = saved_video_backend[view_stack_depth];
	frameplace = saved_frameplace[view_stack_depth];
	if (view_stack_depth == 0)
		k = saved_tile_width[0];
	else
		k = max(saved_tile_width[view_stack_depth-1],saved_tile_width[view_stack_depth]);
	j = 0;
	for (i = 0; i <= k; i++) {
		ylookup[i] = j;
		j += bytesperline;
	}
	setvlinebpl(bytesperline);

done:
#ifdef FATE_RENDER_UNIT
	return;
#else
	finish_restored_view();
#endif
}
