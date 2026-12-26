// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.

/* Diagonal tile transpose. See docs/BUILD-SOURCE-REFERENCES.md. */
extern short tilesizx[], tilesizy[];
extern long waloff[];

#pragma aux swapchar =\
	"mov cl, [eax]",\
	"mov ch, [ebx]",\
	"mov [ebx], cl",\
	"mov [eax], ch",\
	parm [eax][ebx]\
	modify exact [ecx]\

#pragma aux swapchar2 =\
	"add esi, ebx",\
	"mov cx, [eax]",\
	"mov dl, [ebx]",\
	"mov [ebx], cl",\
	"mov dh, [esi]",\
	"mov [esi], ch",\
	"mov [eax], dx",\
	parm [eax][ebx][esi]\
	modify exact [ecx edx esi]\

#ifndef FATE_RENDER_UNIT
extern void restore_square_tile_rotation(void);
#pragma aux restore_square_tile_rotation aborts modify exact [];
#endif

void squarerotatetile(short tile)
{
    long i, j, double_stride, width, height;
    char *row, *column;

    width = tilesizx[tile];
    height = tilesizy[tile];
    if (width == height) {
        /* Walk back from the diagonal. An odd index needs one single swap
           before the paired exchanges can transpose the remaining pixels. */
        double_stride = width << 1;
        for (i = width - 1; i >= 0; i--) {
            row = (char *)(waloff[tile] + i * (width + 1));
            column = row;
            if (i & 1) {
                row--;
                column -= width;
                swapchar(row, column);
            }
            for (j = (i >> 1) - 1; j >= 0; j--) {
                row -= 2;
                column -= double_stride;
                swapchar2(row, column, width);
            }
        }
    }
#ifdef FATE_RENDER_UNIT
    return;
#else
    restore_square_tile_rotation();
#endif
}
