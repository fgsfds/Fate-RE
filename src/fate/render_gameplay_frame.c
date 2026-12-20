// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release.
/* Gameplay camera interpolation, split views and overlays. */
#define min(a,b) (((a) < (b)) ? (a) : (b))
#define max(a,b) (((a) > (b)) ? (a) : (b))
#define OFFSCREEN_TILE 4094
#define RIPPLE_TILE 290
#define GUN_TILE 102
#define DETAIL_KEY 63
#define WINDOW windowx1,windowy1,windowx2,windowy2

#pragma pack(1)
typedef struct {
    signed char forward, side, turn;
    short buttons;
} FrameInput;
typedef struct {
    unsigned char before_floor_shade[28];
    signed char floorshade;
    unsigned char after_floor_shade[11];
} FrameSector;
#pragma pack()

extern long smoothratio, posx[], posy[], posz[], horiz[], zoom[];
extern long oposx[], oposy[], oposz[], ohoriz[], ozoom[];
extern short ang[], oang[], cursectnum[];
extern short numplayers, connecthead, connectpoint2[], screenpeek, myconnectindex;
extern char dimensionmode[], network_enabled, video_backend, frame2draw[];
extern long frameskipcnt[], xdim, ydim, windowx1, windowx2, windowy1, windowy2;
extern long viewingrange, world_tilt, waloff[];
extern volatile long totalclock;
extern short startumost[], startdmost[], tilesizx[], tilesizy[], overlay_enabled[];
extern char walock[], detailmode, overlay_column_top[], gotpic[], show2dsector[];
extern FrameSector sector[];
extern short weapon_tile, weapon_x_offset, weapon_y_offset;
extern short close_hit_tile, close_hit_frame, toggled_mode, overhead_map_width;
extern long close_hit_last_tick, cachecount;
extern FrameInput weapon_input[];
extern volatile char key_state[];
extern char gameplay_hud_key, cursor_mode, error_buffer[];
extern char timed_message_source[], timed_message_length, status_message_buffer[];
extern long timed_message_deadline, frame_text_message_timeout;
extern short frame_sync_error;
extern char frame_missed_packet;
extern const char listener_view_format[], frame_out_of_sync_text[], frame_missed_packet_text[];

extern void dointerpolations(void);
extern void apply_crush_view_kick(void);
extern void restoreinterpolations(void);
extern void setview(long,long,long,long);
extern void drawrooms(long,long,long,short,long,short);
extern void update_sprite_view(long,long);
extern void drawmasks(void);
extern void allocache(long *,long,char *);
extern void setviewtotile(short,long,long);
extern void setviewback(void);
extern void rotatesprite(long,long,long,long,long,long,long,long,long,long,long,long);
extern void play_sound(long,long,long,long);
extern void draw_weapon_overlay(long,int,int,int,int,int);
extern void draw_inventory_panel(void);
extern void draw_status_panel(void);
extern void draw_screen_text(long,long,long,long,const char *,int);
extern void animate_ripple_texture(unsigned char *);
extern void finalize_board_state(short);
extern void clearview(long);
extern void drawmapview(long,long,long,short);
extern void draw_map_overlays(long,long,long,short);
extern int format_string(char *,const char *,...);
extern unsigned measure_message(const char *);
extern void draw_status_banner(void);
extern void nextpage(void);

extern long mulscale16(long, long);
#pragma aux mulscale16 = "imul ebx" "shrd eax,edx,16" \
    parm nomemory [eax] [ebx] modify exact [eax edx];

extern long dmulscale12(long, long, long, long);
#pragma aux dmulscale12 = "imul ebx" "xchg eax,esi" "mov ebx,edx" "imul edi" \
    "add eax,esi" "adc edx,ebx" "shrd eax,edx,12" \
    parm nomemory [eax] [ebx] [esi] [edi] modify exact [eax ebx edx esi];

/* The map width is a signed word in this call. */
extern long scale(long,short,long);
#pragma aux scale = "imul ebx" "idiv ecx" \
    parm nomemory [eax] [ebx] [ecx] modify exact [eax edx];

/* The historical build uses the expressions at each case. Watcom 10.5
 * needs explicit common edges to avoid reloading the dimensions.
 * Each bundled pass still renders an entire frame. */
#if defined(FRAME_CAMERA)
# define render_playback_frame render_camera_pass
#elif defined(FRAME_SELECTION)
# define render_playback_frame render_selection_pass
#elif defined(FRAME_OVERLAY)
# define render_playback_frame render_overlay_pass
#endif
#if defined(FRAME_SELECTION) || defined(FRAME_OVERLAY)
# define BYTE_VALUE(x) ((unsigned)(x))
# define SIGNED_VALUE(x) ((long)(x))
#else
# define BYTE_VALUE(x) (x)
# define SIGNED_VALUE(x) (x)
#endif

void render_playback_frame(short snum, long dasmoothratio)
{
    long i, j, k, charsperline;
    long x1, y1, x2, y2, dist, maxdist;
    long cposx, cposy, cposz, choriz, czoom;
    long tiltlock;
    short cang;

    /* Interpolate the camera before switching to a split or offscreen view. */
    smoothratio = max(min(dasmoothratio,65536),0);
    dointerpolations();
    apply_crush_view_kick();

    cposx = oposx[snum]+mulscale16(posx[snum]-oposx[snum],smoothratio);
    cposy = oposy[snum]+mulscale16(posy[snum]-oposy[snum],smoothratio);
    cposz = oposz[snum]+mulscale16(posz[snum]-oposz[snum],smoothratio);
    choriz = ohoriz[snum]+mulscale16(horiz[snum]-ohoriz[snum],smoothratio);
    czoom = ozoom[snum]+mulscale16(zoom[snum]-ozoom[snum],smoothratio);
    cang = oang[snum]+mulscale16(((ang[snum]+1024-oang[snum])&2047)-1024,smoothratio);

    if (BYTE_VALUE(dimensionmode[snum]) != 2)
    {
        if ((SIGNED_VALUE(numplayers) > 1) && (network_enabled == 0))
        {
            if (BYTE_VALUE(video_backend) == 2)
            {
                for(i=connecthead;i>=0;i=connectpoint2[i]) frame2draw[i] = 0;
                frame2draw[snum] = 1;
                /* Pick nearby views, giving more weight to movement and
                 * missed frames. The first round assumes a score that
                 * beats INT32_MIN. Otherwise k has no initial value. */
                x1 = posx[snum]; y1 = posy[snum];
                for(j=(numplayers>>2)+1;j>0;j--)
                {
                    maxdist = 0x80000000;
                    for(i=connecthead;i>=0;i=connectpoint2[i])
                        if (frame2draw[i] == 0)
                        {
                            x2 = posx[i]-x1; y2 = posy[i]-y1;
                            dist = dmulscale12(x2,x2,y2,y2);

                            if (dist < 64) dist = 16384;
                            else if (dist > 16384) dist = 64;
                            else dist = 1048576 / dist;

                            dist *= frameskipcnt[i];

                            if ((posx[i] != oposx[i]) || (posy[i] != oposy[i]) ||
                                 (posz[i] != oposz[i]) || (ang[i] != oang[i]) ||
                                 (horiz[i] != ohoriz[i])) dist += dist;

                            if (dist > maxdist) { maxdist = dist; k = i; }
                        }

                    for(i=connecthead;i>=0;i=connectpoint2[i])
                        frameskipcnt[i] += (frameskipcnt[i]>>3)+1;
                    frameskipcnt[k] = 0;

                    frame2draw[k] = 1;
                }
            }
            else
            {
                for(i=connecthead;i>=0;i=connectpoint2[i]) frame2draw[i] = 1;
            }

            for(i=connecthead,j=0;i>=0;i=connectpoint2[i],j++)
                if (frame2draw[i] != 0)
                {
#if defined(FRAME_SELECTION)
                    long count = numplayers;
                    long xlast = xdim-1, ylast = ydim-1;
                    long ymid = ydim>>1, xmid = xdim>>1;
                    long yend2 = ymid-1;
# define MID_RIGHT (xmid-1)
                    if (count <= 4)
#elif defined(FRAME_CAMERA) || defined(FRAME_OVERLAY)
                    long xlast = xdim-1, ylast = ydim-1;
                    long xmid = xdim>>1, ymid = ydim>>1;
                    long xend2 = xmid-1, yend2 = ymid-1;
# define MID_RIGHT xend2
                    if (SIGNED_VALUE(numplayers) <= 4)
#else
# define xlast (xdim-1)
# define ylast (ydim-1)
# define xmid (xdim>>1)
# define ymid (ydim>>1)
# define MID_RIGHT (xmid-1)
# define yend2 (ymid-1)
                    if (numplayers <= 4)
#endif
                    {
                        switch(j)
                        {
                            case 0: setview(0,0,MID_RIGHT,yend2); break;
                            case 1: setview(xmid,0,xlast,yend2); break;
                            case 2: setview(0,ymid,MID_RIGHT,ylast); break;
                            case 3: setview(xmid,ymid,xlast,ylast); break;
                        }
                    }
                    else
#ifdef FRAME_OVERLAY
                    if ((unsigned)j <= 15)
#endif
                    {
#if defined(FRAME_CAMERA) || defined(FRAME_OVERLAY) || defined(FRAME_SELECTION)
                        long xquarter = xdim>>2, yquarter = ydim>>2;
                        long xend1 = xquarter-1, yend1 = yquarter-1;
                        long xthird = xdim-xquarter, ythird = ydim-yquarter;
                        long xend3 = xthird-1, yend3 = ythird-1;
#else
# define xquarter (xdim>>2)
# define yquarter (ydim>>2)
# define xend1 (xquarter-1)
# define yend1 (yquarter-1)
# define xthird (xdim-xquarter)
# define ythird (ydim-yquarter)
# define xend3 (xthird-1)
# define yend3 (ythird-1)
#endif
                        switch(j)
                        {
                            case 0: setview(0,0,xend1,yend1); break;
                            case 1: setview(xquarter,0,MID_RIGHT,yend1); break;
                            case 2: setview(xmid,0,xend3,yend1); break;
                            case 3: setview(xthird,0,xlast,yend1); break;
                            case 4: setview(0,yquarter,xend1,yend2); break;
                            case 5: setview(xquarter,yquarter,MID_RIGHT,yend2); break;
                            case 6: setview(xmid,yquarter,xend3,yend2); break;
                            case 7: setview(xthird,yquarter,xlast,yend2); break;
                            case 8: setview(0,ymid,xend1,yend3); break;
                            case 9: setview(xquarter,ymid,MID_RIGHT,yend3); break;
                            case 10: setview(xmid,ymid,xend3,yend3); break;
                            case 11: setview(xthird,ymid,xlast,yend3); break;
                            case 12: setview(0,ythird,xend1,ylast); break;
                            case 13: setview(xquarter,ythird,MID_RIGHT,ylast); break;
                            case 14: setview(xmid,ythird,xend3,ylast); break;
                            case 15: setview(xthird,ythird,xlast,ylast); break;
                        }
                    }
                    if (i == snum)
                    {
                        drawrooms(cposx,cposy,cposz,cang,choriz,cursectnum[i]);
                        update_sprite_view(cposx,cposy);
                    }
                    else
                    {
                        drawrooms(posx[i],posy[i],posz[i],ang[i],horiz[i],cursectnum[i]);
                        update_sprite_view(posx[i],posy[i]);
                    }
                    drawmasks();
                }
        }
        else
        {
            tiltlock = world_tilt;
            if ((tiltlock != 0) || (detailmode != 0))
            {
                walock[OFFSCREEN_TILE] = 255;
                if (waloff[OFFSCREEN_TILE] == 0)
                    allocache(&waloff[OFFSCREEN_TILE],320L*320L,&walock[OFFSCREEN_TILE]);
                if ((tiltlock&1023) == 0)
                    setviewtotile(OFFSCREEN_TILE,200L>>detailmode,320L>>detailmode);
                else
                    setviewtotile(OFFSCREEN_TILE,320L>>detailmode,320L>>detailmode);
                /* Mask the side strips on a quarter turn. */
                if ((tiltlock&1023) == 512)
                {
                    j = (260L>>detailmode);
                    for(i=(60L>>detailmode)-1;i>=0;i--)
                    {
                        startumost[i] = 1; startumost[i+j] = 1;
                        startdmost[i] = 0; startdmost[i+j] = 0;
                    }
                }
            }

            /* Clip the 3D view against the weapon and restore it after drawing. */
            if ((overlay_enabled[screenpeek] > 0) && (windowx1 == 0) && (windowx2 == 319)
                && (viewingrange == 65536) && (tiltlock == 0))
            {
                x1 = 160-(tilesizx[GUN_TILE]>>1);
                y1 = 184-(tilesizy[GUN_TILE]>>1);
                for(i=0;i<tilesizx[GUN_TILE];i++)
                    startdmost[x1+i] = min(windowy2+1,y1+overlay_column_top[i]);
            }

            drawrooms(cposx,cposy,cposz,cang,choriz,cursectnum[snum]);
            update_sprite_view(cposx,cposy);
            drawmasks();

            if ((tiltlock != 0) || (detailmode != 0))
            {
                setviewback();
                rotatesprite(160<<16,100<<16,65536+(detailmode<<16),tiltlock+512,OFFSCREEN_TILE,0,0,70,WINDOW);
                walock[OFFSCREEN_TILE] = 1;
            }

            if (overlay_enabled[screenpeek] > 0)
            {
                if ((windowx1 == 0) && (windowx2 == 319) && (viewingrange == 65536) && (tiltlock == 0))
                {
                    x1 = 160-(tilesizx[GUN_TILE]>>1);
                    y1 = windowy2+1;
                    for(i=0;i<tilesizx[GUN_TILE];i++) startdmost[x1+i] = y1;
                }
                rotatesprite(160<<16,184<<16,65536,0,GUN_TILE,sector[cursectnum[screenpeek]].floorshade,0,2,WINDOW);
            }

            if (close_hit_tile)
            {
                if (close_hit_last_tick == -1)
                {
                    close_hit_last_tick = totalclock;
                    play_sound(94,0,0,0);
                }
                if (SIGNED_VALUE(close_hit_frame) <= 3)
                {
                    rotatesprite(160<<16,100<<16,4<<16,0,close_hit_tile+close_hit_frame,0,0,2,WINDOW);
                    if (totalclock-close_hit_last_tick > 12)
                    {
                        close_hit_frame++;
                        close_hit_last_tick = totalclock;
                    }
                }
                else
                {
                    close_hit_tile = 0;
                    close_hit_frame = 0;
                    close_hit_last_tick = -1;
                }
            }
            if (weapon_tile)
                draw_weapon_overlay(weapon_tile,sector[cursectnum[screenpeek]].floorshade,
                    weapon_input[screenpeek].forward|weapon_input[screenpeek].turn|weapon_input[screenpeek].side,
                    weapon_input[screenpeek].buttons&256,weapon_x_offset,weapon_y_offset);

            if (key_state[gameplay_hud_key] > 0)
            {
                key_state[gameplay_hud_key] = 0;
                cursor_mode = ~cursor_mode;
            }
            if (cursor_mode) draw_inventory_panel();
            if (toggled_mode) draw_status_panel();
            draw_screen_text(0,100,31,-1,error_buffer,1);
            if (cachecount)
            {
                rotatesprite(304<<16,16<<16,32768,0,861,0,0,2,WINDOW);
                cachecount = 0;
            }
        }
    }

    if (SIGNED_VALUE(gotpic[RIPPLE_TILE>>3] & (1<<(RIPPLE_TILE&7))) > 0)
    {
        gotpic[RIPPLE_TILE>>3] &= ~(1<<(RIPPLE_TILE&7));
        if (waloff[RIPPLE_TILE])
            animate_ripple_texture((unsigned char *)waloff[RIPPLE_TILE]);
    }
    if ((show2dsector[cursectnum[snum]>>3] & (1<<(cursectnum[snum]&7))) == 0)
        finalize_board_state(cursectnum[snum]);

    if (BYTE_VALUE(dimensionmode[snum]) != 3)
    {
        i = scale(czoom,overhead_map_width,320);
        if (BYTE_VALUE(dimensionmode[snum]) == 2)
        {
            clearview(0);
            drawmapview(cposx,cposy,i,cang);
        }
        draw_map_overlays(cposx,cposy,i,cang);
    }

    /* Draw timed text in forty-character rows above the status area. */
    if (timed_message_length > 0)
    {
        charsperline = 40;
        for(i=0;i<=timed_message_length;i+=charsperline)
        {
            for(j=0;j<charsperline;j++)
                status_message_buffer[j] = timed_message_source[i+j];
            if (timed_message_length < i+charsperline)
                status_message_buffer[timed_message_length-i] = 0;
            else
                status_message_buffer[charsperline] = 0;
            draw_screen_text(0,160+((i/charsperline)<<3)-(((timed_message_length-1)/charsperline)<<3),
                             151,-1,status_message_buffer,0);
        }
        if (totalclock > timed_message_deadline) timed_message_length = 0;
    }

    if ((SIGNED_VALUE(numplayers) >= 2) && (screenpeek != myconnectindex))
    {
        for(i=connecthead,j=1;i>=0;i=connectpoint2[i],j++)
            if (i == screenpeek) break;
        format_string(status_message_buffer,listener_view_format,j);
        draw_screen_text((xdim>>1)-(measure_message(status_message_buffer)<<2),0,24,-1,status_message_buffer,0);
    }

    if (frame_sync_error) draw_screen_text(68,84,31,0,frame_out_of_sync_text,0);
    if (frame_missed_packet) draw_screen_text(68,92,31,0,frame_missed_packet_text,0);
    if (frame_text_message_timeout > totalclock) draw_status_banner();
    nextpage();
    if (key_state[DETAIL_KEY] > 0)
    {
        key_state[DETAIL_KEY] = 0;
        detailmode ^= 1;
    }
    restoreinterpolations();
}
