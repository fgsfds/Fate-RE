/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */

extern short tilesizx[], tilesizy[];
extern unsigned char *waloff[];
extern void restore_square_tile_rotation(void);
#pragma aux restore_square_tile_rotation aborts modify exact [eax];

/* Preserve the register frame consumed by the shared return. */
extern int square_tile_entry(short tile);
#pragma aux square_tile_entry = "push ebp" \
    "sub esp,10h" "push eax" "cwde" parm [ax] value [eax] modify exact [eax];
extern int tile_width_in_edi(int width);
#pragma aux tile_width_in_edi = "" parm [edi] value [edi] modify exact [];
extern void check_square_tile(int width, int height);
#pragma aux check_square_tile = "mov dword ptr [esp+0ch],edi" "cmp eax,edi" \
    "jne restore_square_tile_rotation" parm [edi] [eax] modify exact [];
extern void save_double_stride(int);
#pragma aux save_double_stride = "mov dword ptr [esp+8],eax" parm [eax] modify exact [];
extern void save_last_column(int);
#pragma aux save_last_column = "mov dword ptr [esp+4],eax" parm [eax] modify exact [];
extern int tile_column(void);
#pragma aux tile_column = "mov ebx,dword ptr [esp+4]" value [ebx] modify exact [ebx];
extern int prepare_tile_column(int column);
#pragma aux prepare_tile_column = "mov ebp,dword ptr [esp+0ch]" "inc ebp" "imul ebp,ebx" \
    "movsx edi,word ptr [esp]" parm [ebx] value [edi] modify exact [edi];
extern unsigned char *tile_pixels_in_edi(unsigned char *pixels);
#pragma aux tile_pixels_in_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned char tile_column_low_byte(unsigned char *pixels);
#pragma aux tile_column_low_byte = "add edi,ebp" "mov ah,byte ptr [esp+4]" "mov ebp,edi" \
    parm [edi] value [ah] modify exact [ah];

extern unsigned char *previous_single(void);
#pragma aux previous_single = "mov esi,dword ptr [esp+0ch]" "dec edi" "sub ebp,esi" \
    "mov eax,edi" "mov ebx,ebp" value [eax] modify exact [eax ebx esi edi];
extern int pair_column(void);
#pragma aux pair_column = "mov eax,dword ptr [esp+4]" value [eax] modify exact [eax];
extern void save_pair_limit(int);
#pragma aux save_pair_limit = "mov dword ptr [esp+10h],eax" parm [eax] modify exact [];
/* The short branches address the test and the pair body across C statements.
   Marker counts account for the stride load and pair-counter decrement. */
extern void jump_to_pair_test(void);
#pragma aux jump_to_pair_test = "db 0ebh, 25h" /* marker-rel8 +2,+3 */ modify exact [];
extern void repeat_pair_if_nonnegative(void);
#pragma aux repeat_pair_if_nonnegative = "cmp dword ptr [esp+10h],0" "db 7dh, 0d4h" /* marker-rel8 -3,-2 */ modify exact [];
extern void decrement_pair_limit(void);
#pragma aux decrement_pair_limit = "dec dword ptr [esp+10h]" modify exact [];

extern unsigned char *previous_pair(void);
#pragma aux previous_pair = "mov ebx,dword ptr [esp+8]" "mov esi,dword ptr [esp+0ch]" "sub edi,2" "sub ebp,ebx" \
    "mov eax,edi" "mov ebx,ebp" value [eax] modify exact [eax ebx esi edi];
extern unsigned char *column_pixel(void);
#pragma aux column_pixel = value [ebx] modify exact [];
extern int row_stride(void);
#pragma aux row_stride = value [esi] modify exact [];
extern unsigned char *next_in_esi(unsigned char *);
#pragma aux next_in_esi = parm [esi] value [esi] modify exact [];
extern unsigned char in_cl(unsigned char);
#pragma aux in_cl = parm [cl] value [cl] modify exact [];
extern unsigned char in_ch(unsigned char);
#pragma aux in_ch = parm [ch] value [ch] modify exact [];
extern unsigned short in_cx(unsigned short);
#pragma aux in_cx = parm [cx] value [cx] modify exact [];
extern unsigned char low_pixel(void);
#pragma aux low_pixel = value [cl] modify exact [];
extern unsigned char high_pixel(void);
#pragma aux high_pixel = value [ch] modify exact [];
extern unsigned char in_dl(unsigned char);
#pragma aux in_dl = parm [dl] value [dl] modify exact [];
extern unsigned char in_dh(unsigned char);
#pragma aux in_dh = parm [dh] value [dh] modify exact [];
extern unsigned short combined_pair(void);
#pragma aux combined_pair = value [dx] modify exact [];
extern void previous_tile_column(void);
#pragma aux previous_tile_column = "dec dword ptr [esp+4]" modify exact [];
#pragma aux squarerotatetile modify exact [eax];

void squarerotatetile(short tile)
{
    int index = square_tile_entry(tile);
    int width = tile_width_in_edi(tilesizx[index]);
    int height = tilesizy[index];
    int column;

    check_square_tile(width, height);
    save_double_stride(width * 2);
    save_last_column(width - 1);
    /* Walk backwards across each column above the diagonal. */
    goto check_column;
    do {
        unsigned char *pixels = tile_pixels_in_edi(waloff[prepare_tile_column(column)]);
        if (tile_column_low_byte(pixels) & 1) {
            unsigned char *row = previous_single();
            unsigned char *col = column_pixel();
            unsigned char a = in_cl(*row);
            unsigned char b = in_ch(*col);
            *col = a;
            *row = b;
        }
        /* CX holds two adjacent pixels. Exchange them with the two
           strided pixels, assembling the return word in DL and DH. */
        save_pair_limit((pair_column() >> 1) - 1);
        jump_to_pair_test();
        {
            unsigned char *row = previous_pair();
            unsigned char *col = column_pixel();
            unsigned char *next = next_in_esi(row_stride() + col);
            in_cx(*(unsigned short *)row);
            in_dl(*col);
            *col = low_pixel();
            in_dh(*next);
            *next = high_pixel();
            *(unsigned short *)row = combined_pair();
        }
        decrement_pair_limit();
        repeat_pair_if_nonnegative();
        previous_tile_column();
check_column:;
    } while ((column = tile_column()) >= 0);
    restore_square_tile_rotation();
}
