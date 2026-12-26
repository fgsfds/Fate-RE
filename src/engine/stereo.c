// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release
#include "vgaport.h"

extern long page, stereopixelwidth;
extern void setverts(long,long,long,long,long,long);
#ifndef FATE_ENGINE_UNIT
#pragma aux kinp =\
	"in al, dx",\
	parm nomemory [edx]\
	modify exact [eax]\

#pragma aux copybuf =\
	"rep movsd",\
	parm [esi][edi][ecx]\
	modify exact [ecx esi edi]\

#endif

void stereoinit(void)
{
	long i;

	setverts(510L,487L,0L,479L,12L,479L);

	outp(0x3d4,vga_index(0x38)); outp(0x3d5,vga_index(0x48));           //S3 Extensions enable #1
	outp(0x3d4,vga_index(0x39)); outp(0x3d5,vga_index(0xa5));           //S3 Extensions enable #2
	outp(0x3d4,vga_index(0x31)); outp(0x3d5,kinp(0x3d5)|9);   //Init for start address

	outp(0x3d4,vga_index(0x9)); outp(0x3d5,kinp(0x3d5)&(255-1));
}

#ifdef FATE_ENGINE_UNIT
/* The vertical timing routine sits between the two stereo functions. */
#include "vgavtime.c"
void stereoblit(long dastereopage, unsigned char *stereobuf)
#else
stereoblit(long dastereopage, char *stereobuf)
#endif
{
	if (stereopixelwidth >= 0)
	{
		if (dastereopage == 0)
		{
			outp(0x3d4,vga_index(0x35)); outp(0x3d5,page+0); copybuf(stereobuf+stereopixelwidth,(unsigned char *)0xa0000,64000>>2);
		}
		else
		{
			outp(0x3d4,vga_index(0x35)); outp(0x3d5,page+1); copybuf(stereobuf,(unsigned char *)0xa4000,49152>>2);
			outp(0x3d4,vga_index(0x35)); outp(0x3d5,page+2); copybuf(stereobuf+49152,(unsigned char *)0xa0000,14848>>2);
		}
	}
	else
	{
	}
}
