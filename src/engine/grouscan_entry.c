/* Build Engine & Tools copyright (c) 1993-1997 Ken Silverman. See BUILDLIC.TXT. */
#include "bgeom.h"

extern unsigned char picanm[], walock[], gotpic[], pow2char[];
extern short globalpicnum, tilesizx[], tilesizy[];
extern long camera_x, camera_y, camera_z, globalorientation, globalshade, globalpal;
extern long waloff[];
extern void grouscan_restore_stack(void);
extern long getceilzofslope(long sector_num, long x, long y);
extern long getflorzofslope(long sector_num, long x, long y);
#pragma aux getceilzofslope parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx ecx edx];
#pragma aux getflorzofslope parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx ecx edx];
extern long animateoffs(long tile, long sector_num);
#pragma aux animateoffs parm [eax] [edx] value [eax] modify exact [eax ebx ecx edx];
extern void loadtile(long tile);
#pragma aux loadtile parm [eax] modify exact [eax ebx ecx edx esi edi];

/* The five public entry points share the same stack and live registers.
 * ESI retains the sector index until animation, EBP points at its fields. */
extern void in_al(unsigned char palette);
#pragma aux in_al = "" parm [al] modify exact [];
extern short slope_sector(void);
#pragma aux slope_sector = "" value [si] modify exact [];
extern long from_dx(void);
#pragma aux from_dx = "" value [edx] modify exact [];
extern void save_sector(long sector_num);
#pragma aux save_sector = "" parm [esi] modify exact [];
extern short current_sector(void);
#pragma aux current_sector = "" value [bx] modify exact [];
extern void set_sector(long sector_num);
#pragma aux set_sector = "" parm [ecx] modify exact [];
extern void store_plane(void);
#pragma aux store_plane = "mov byte ptr [esp + 0x64], cl" modify exact [];
extern long from_ax(void);
#pragma aux from_ax = value [eax] modify exact [];
extern void in_ax(long value);
#pragma aux in_ax = "" parm [eax] modify exact [];
extern long from_bx(void);
#pragma aux from_bx = value [ebx] modify exact [];
extern void in_bx(long value);
#pragma aux in_bx = "" parm [ebx] modify exact [];
extern long from_cx(void);
#pragma aux from_cx = value [ecx] modify exact [];
extern const sectortype *scan_sector(void);
#pragma aux scan_sector = value [ebp] modify exact [];
extern void in_dx(long value);
#pragma aux in_dx = "" parm [edx] modify exact [];

extern void save_slope_scan_frame(void);
#pragma aux save_slope_scan_frame = "push esi" "push edi" "push ebp" "sub esp, 0x60" "push eax" "push edx" modify exact [];

extern void read_sector_table(void);
#pragma aux read_sector_table = "mov ebp, offset sector" modify exact [];

extern void select_floor_plane(void);
#pragma aux select_floor_plane = "add ebp, eax" "cmp byte ptr [esp + 0x64], 0" "db 75h, 52h" /* marker-rel8 +3,+4 */ modify exact [];

extern void require_visible_ceiling(long height);
#pragma aux require_visible_ceiling = "cmp eax, dword ptr [camera_z]" "jge near grouscan_restore_stack" \
    parm [eax] modify exact [eax ebx ecx edx esi edi];

extern void require_visible_floor(long height);
#pragma aux require_visible_floor = "cmp eax, dword ptr [camera_z]" "jle near grouscan_restore_stack" \
    parm [eax] modify exact [eax ebx ecx edx esi edi];

extern void save_plane_slope(long heinum);
#pragma aux save_plane_slope = "mov dword ptr [esp + 0x1c], eax" parm [eax] modify exact [];

extern void use_ceiling_tile(void);
#pragma aux use_ceiling_tile = "db 0ebh, 50h" /* marker-rel8 +2,+3 */ aborts modify exact [];

void grouscan(void);
#pragma aux grouscan aborts;

void grouscan(void)
{
    /* Save the shared raster frame and choose ceiling or floor. */
    save_slope_scan_frame();
    save_sector(from_bx());
    store_plane();
    set_sector(current_sector());
    /* The 40-byte sector stride is (4 + 1) * 8. */
    in_ax(from_cx());
    in_ax(from_ax() << 2);
    in_ax(from_ax() + from_cx());
    read_sector_table();
    in_ax(from_ax() << 3);
    select_floor_plane();

    require_visible_ceiling(getceilzofslope(from_cx(), camera_x, camera_y));
    globalorientation = scan_sector()->ceilingstat;
    globalpicnum = scan_sector()->ceilingpicnum;
    globalshade = scan_sector()->ceilingshade;
    in_ax(0);
    in_al(scan_sector()->ceilingpal);
    globalpal = from_ax();
    save_plane_slope(scan_sector()->ceilingheinum);
    in_ax(scan_sector()->ceilingz);
    use_ceiling_tile();
}

void grouscan_select_floor(void);
#pragma aux grouscan_select_floor aborts;

void grouscan_select_floor(void)
{
    require_visible_floor(getflorzofslope(from_cx(), camera_x, camera_y));
    globalorientation = scan_sector()->floorstat;
    globalpicnum = scan_sector()->floorpicnum;
    globalshade = scan_sector()->floorshade;
    in_ax(0);
    in_al(scan_sector()->floorpal);
    globalpal = from_ax();
    save_plane_slope(scan_sector()->floorheinum);
    in_ax(scan_sector()->floorz);
}

extern void save_plane_height(void);
#pragma aux save_plane_height = "mov dword ptr [esp + 0x28], eax" modify exact [];

void grouscan_select_tile(void);
#pragma aux grouscan_select_tile aborts;

void grouscan_select_tile(void)
{
    long tile;
    save_plane_height();
    tile = globalpicnum;
    if (picanm[tile * 4] & 0xc0)
        globalpicnum += (short)animateoffs(tile, slope_sector());
}

extern void require_tile_dimensions(void);
#pragma aux require_tile_dimensions = "cmp word ptr [eax + tilesizx], 0" "jle near grouscan_restore_stack" \
    "cmp word ptr [eax + tilesizy], 0" "jle near grouscan_restore_stack" modify exact [eax];

void grouscan_require_tile(void);
#pragma aux grouscan_require_tile aborts;

void grouscan_require_tile(void)
{
    in_dx(globalpicnum);
    /* Tile dimensions are arrays of 16-bit values. */
    in_ax(from_dx() * 2);
    require_tile_dimensions();
    if (!waloff[from_dx()]) {
        loadtile(from_dx());
    }
}

extern void in_low_word(short value);
#pragma aux in_low_word = "" parm [ax] modify exact [];

/* Keep the original immediate-byte store encoding. */
extern void warm_slope_tile(void);
#pragma aux warm_slope_tile = "mov byte ptr [eax + walock], 199" modify exact [];

extern unsigned char from_dl(void);
#pragma aux from_dl = value [dl] modify exact [];

extern void in_dl(unsigned char value);
#pragma aux in_dl = "" parm [dl] modify exact [];

extern unsigned char from_bl(void);
#pragma aux from_bl = value [bl] modify exact [];

extern void in_bl(unsigned char value);
#pragma aux in_bl = "" parm [bl] modify exact [];

void grouscan_touch_tile(void);
#pragma aux grouscan_touch_tile aborts;

void grouscan_touch_tile(void)
{
    /* Warm unlocked tiles and set this tile's bit in the usage bitmap. */
    in_low_word(globalpicnum);
    in_ax((short)from_ax());
    in_bx(from_ax());
    if (walock[from_ax()] < 200)
        warm_slope_tile();
    in_ax((unsigned long)from_ax() >> 3);
    in_bx(from_bx() & 7);
    in_dl(gotpic[from_ax()]);
    in_bl(pow2char[from_bx()]);
    in_dl(from_dl() | from_bl());
    gotpic[from_ax()] = from_dl();
}
