/* Finish the split iterator, or draw the single gameplay view and its overlay. */
typedef union {
    unsigned long full;
    short word;
} WorldWordHome;

typedef struct {
    WorldWordHome player;
    long zoom, z, horizon, y, x;
    unsigned char viewport_homes[0x2c];
    long scratch_44, scratch_48;
    unsigned long scratch_4c;
    WorldWordHome angle;
} RenderWorldFrame;

typedef struct {
    unsigned char before_floor_shade[28];
    signed char floor_shade;
    unsigned char after_floor_shade[11];
} RenderWorldSector;

typedef char render_world_frame_size[sizeof(RenderWorldFrame) == 84 ? 1 : -1];
typedef char render_world_sector_size[sizeof(RenderWorldSector) == 40 ? 1 : -1];

extern volatile short next_player[16], player_sector[16], listener_index, overlay_enabled[16];
extern volatile long world_tilt, viewingrange, window_left, window_right, window_top, window_bottom;
extern volatile unsigned char world_scale_shift, offscreen_tile_lock, overlay_column_delta[];
extern volatile long offscreen_tile_handle;
extern volatile short startumost[], startdmost[], overlay_width, overlay_height;
extern volatile RenderWorldSector world_sectors[];

extern void allocache(volatile long *, long, volatile unsigned char *);
#pragma aux allocache parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern void setviewtotile(short tile, long width, long height);
#pragma aux setviewtotile parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern void setviewback(void);
#pragma aux setviewback modify exact [eax];
extern void drawrooms(long, long, long, short, long, short);
#pragma aux drawrooms parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];
extern void update_sprite_view(long, long);
#pragma aux update_sprite_view parm [eax] [edx] modify exact [eax edx];
extern void drawmasks(void);
#pragma aux drawmasks modify exact [eax];
extern void rotatesprite(long, long, long, long, long, long, long, long, long, long, long, long);
#pragma aux rotatesprite parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

extern long world_eax(long), world_edx(long), world_ebx(long), world_ecx(long);
extern long world_esi(long), world_edi(long), world_ebp(void);
#pragma aux world_eax = "" parm [eax] value [eax] modify exact [];
#pragma aux world_edx = "" parm [edx] value [edx] modify exact [];
#pragma aux world_ebx = "" parm [ebx] value [ebx] modify exact [];
#pragma aux world_ecx = "" parm [ecx] value [ecx] modify exact [];
#pragma aux world_esi = "" parm [esi] value [esi] modify exact [];
#pragma aux world_edi = "" parm [edi] value [edi] modify exact [];
#pragma aux world_ebp = "" value [ebp] modify exact [];
extern unsigned char world_dh(unsigned char), world_cl(unsigned char);
#pragma aux world_dh = "" parm [dh] value [dh] modify exact [];
#pragma aux world_cl = "" parm [cl] value [cl] modify exact [];

#define WRAP_ADD(a, b) ((long)((unsigned long)(a) + (unsigned long)(b)))
#define WRAP_SUB(a, b) ((long)((unsigned long)(a) - (unsigned long)(b)))
#define OFFSCREEN_TILE 0xffe
#define OVERLAY_TILE 0x66

/* The split draw and visibility guard both reach this iterator advance.
   The native result is the next signed player link in EBP. */
long render_gameplay_split_advance(volatile RenderWorldFrame);
#pragma aux render_gameplay_split_advance parm caller [] value [ebp] modify exact [ecx];
long render_gameplay_split_advance(volatile RenderWorldFrame frame)
{
    long view = world_ecx(WRAP_ADD(frame.scratch_4c, 1));
    long next = next_player[world_ebp()];
    frame.scratch_4c = (unsigned long)view;
    return next;
}

/* The first-player initializer can enter here without advancing. */
int render_gameplay_split_continue(void);
#pragma aux render_gameplay_split_continue value [eax] modify exact [eax];
int render_gameplay_split_continue(void)
{
    return world_ebp() >= 0;
}

void render_gameplay_world(volatile RenderWorldFrame);
#pragma aux render_gameplay_world parm caller [] modify exact [eax ebx ecx edx edi];
void render_gameplay_world(volatile RenderWorldFrame frame)
{
    long tilt, cached, width, height, column, edge, row, at;
    long listener, sector, x, y, z, angle, horizon, shade, scale;
    long left, top, right, bottom;
    unsigned int shift;

    tilt = world_esi(world_tilt);
    if (tilt != 0 || world_scale_shift != 0) {
        cached = offscreen_tile_handle;
        offscreen_tile_lock = world_dh(255);
        if (cached == 0)
            allocache(&offscreen_tile_handle, 0x19000L, &offscreen_tile_lock);

        if (!(tilt & 1023)) {
            shift = world_cl(world_scale_shift) & 31U;
            width = world_edx(200L >> shift);
            height = world_ebx(320L >> shift);
        } else {
            shift = world_cl(world_scale_shift) & 31U;
            width = world_edx(320L >> shift);
            height = world_ebx(width);
        }
        setviewtotile(OFFSCREEN_TILE, width, height);
        if ((tilt & 1023) == 512) {
            shift = world_cl(world_scale_shift) & 31U;
            frame.scratch_4c = 260UL >> shift;
            column = (60L >> shift) - 1;
            while (column >= 0) {
                long second_base = (long)frame.scratch_4c;
                startumost[column] = 1;
                at = WRAP_ADD(second_base, column);
                startdmost[column] = 0;
                --column;
                startumost[at] = 1;
                startdmost[at] = 0;
            }
        }
    }

    listener = world_eax(listener_index);
    if (overlay_enabled[listener] <= 0)
        goto draw_world;
    if (window_left != 0)
        goto draw_world;
    if (window_right != 319)
        goto draw_world;
    if (viewingrange != 65536)
        goto draw_world;
    if (tilt != 0)
        goto draw_world;

    width = overlay_width;
    left = 160 - (width >> 1);
    height = overlay_height;
    frame.scratch_48 = left;
    frame.scratch_44 = 184 - (height >> 1);
    row = frame.scratch_44;
    for (column = 0; column < overlay_width; ++column) {
        edge = WRAP_ADD(window_bottom, 1);
        at = WRAP_ADD(row, overlay_column_delta[column]);
        if (edge < at)
            at = edge;
        edge = WRAP_ADD(frame.scratch_48, column);
        startdmost[edge] = (short)at;
    }

draw_world:
    sector = world_eax(player_sector[frame.player.word]);
    horizon = world_edi(frame.horizon);
    angle = world_ecx(frame.angle.word);
    z = world_ebx(frame.z);
    y = world_edx(frame.y);
    x = world_eax(frame.x);
    drawrooms(x, y, z, (short)angle, horizon, (short)sector);
    y = world_edx(frame.y);
    x = world_eax(frame.x);
    update_sprite_view(x, y);
    drawmasks();

    if (tilt != 0 || world_scale_shift != 0) {
        setviewback();
        bottom = window_bottom;
        right = world_eax(window_right);
        top = world_edx(window_top);
        left = world_ebx(window_left);
        scale = (long)(((unsigned long)world_scale_shift << 16) + 65536UL);
        angle = WRAP_ADD(tilt, 512);
        rotatesprite(160L << 16, 100L << 16, scale, angle,
                     OFFSCREEN_TILE, 0, 0, 0x46, left, top, right, bottom);
        offscreen_tile_lock = 1;
    }

    listener = world_eax(listener_index);
    if (overlay_enabled[listener] <= 0)
        return;
    if (window_left != 0)
        goto draw_overlay;
    if (window_right != 319)
        goto draw_overlay;
    if (viewingrange != 65536)
        goto draw_overlay;
    if (tilt != 0)
        goto draw_overlay;

    width = overlay_width;
    left = 160 - (width >> 1);
    edge = WRAP_ADD(window_bottom, 1);
    frame.scratch_44 = edge;
    frame.scratch_48 = left;
    edge = frame.scratch_44;
    for (column = 0; column < overlay_width; ++column) {
        at = WRAP_ADD(frame.scratch_48, column);
        startdmost[at] = (short)edge;
    }

draw_overlay:
    bottom = world_eax(window_bottom);
    right = world_edx(window_right);
    top = world_ebx(window_top);
    listener = world_eax(listener_index);
    sector = world_edx(player_sector[listener]);
    left = world_ecx(window_left);
    shade = world_eax(world_sectors[sector].floor_shade);
    rotatesprite(160L << 16, 184L << 16, 65536L, 0,
                 OVERLAY_TILE, shade, 0, 2, left, top, right, bottom);
}
