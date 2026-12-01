/* Packed Build layouts: copyright (c) 1993-1997 Ken Silverman; see BUILDLIC.TXT. */
#pragma pack(push, 1)
typedef struct {
    short wallptr, wallnum;
    long ceilingz, floorz;
    short ceilingstat, floorstat, ceilingpicnum, ceilingheinum;
    signed char ceilingshade;
    unsigned char ceilingpal, ceilingxpanning, ceilingypanning;
    short floorpicnum, floorheinum;
    signed char floorshade;
    unsigned char floorpal, floorxpanning, floorypanning, visibility, filler;
    short lotag, hitag, extra;
} Sector;

typedef struct {
    long x, y;
    short point2, nextwall, nextsector, cstat, picnum, overpicnum;
    signed char shade;
    unsigned char pal, xrepeat, yrepeat, xpanning, ypanning;
    short lotag, hitag, extra;
} Wall;

typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum;
    unsigned short ang;
    short owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;

typedef union {
    unsigned long full;
    short low;
} WordHome;

/* The actual caller-cleaned by-value suffix begins at owner ESP+4. */
typedef struct {
    long rotation_x;
    long current_player_sector;
    long phase_index;
    long collision_clear, collision_retries;
    WordHome sector_num, wall_stop, saved_hinge_angle, player, wall_start;
} MotionFrame;
#pragma pack(pop)

typedef char sector_size[sizeof(Sector) == 40 ? 1 : -1];
typedef char wall_size[sizeof(Wall) == 32 ? 1 : -1];
typedef char sprite_size[sizeof(Sprite) == 44 ? 1 : -1];
typedef char frame_size[sizeof(MotionFrame) == 40 ? 1 : -1];

typedef union {
    unsigned short word;
    unsigned char byte[2];
} AngleWord;

extern volatile Sector board_late_sectors[1024];
extern volatile Wall board_late_walls[8192];
extern volatile Sprite board_late_sprites[4096];
extern volatile short board_late_rotation_count, board_late_group_count;
extern volatile short board_late_rotation_sector[], board_late_angle[], board_late_group_length[];
extern volatile short board_late_group_sectors[][128], board_late_sector_sprite_head[1024];
extern volatile short board_late_next_sprite[4096];
extern volatile long board_late_pivot_x[], board_late_pivot_y[], board_late_point_x[][16], board_late_point_y[][16];
extern volatile long board_late_speed[], board_late_min_x[], board_late_max_x[], board_late_min_y[], board_late_max_y[];
extern volatile long board_late_origin[], board_late_target_index[], board_late_target_position[][8], board_late_target_count[];
extern volatile long board_late_pause[], board_late_player_x[16], board_late_player_y[16], board_late_player_z[16];
extern volatile short board_late_first_player, board_late_next_player[16], board_late_player_sector[16];
extern volatile short board_late_player_sprite[16], board_late_player_angle[16];

/* The real rotation result coordinates are written through the callee-cleaned
   output arguments. ECX contains the returned Y coordinate before dragpoint. */
extern void late_rotate(long,long,long,long,int,volatile long *,long *);
#pragma aux late_rotate parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];
extern void late_dragpoint(int,long,long);
#pragma aux late_dragpoint parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int late_setsprite(int,long,long,long);
#pragma aux late_setsprite parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern void late_dispatch(int);
#pragma aux late_dispatch parm [eax] modify exact [eax];

/* Same-register identities carry actual intermediate values. */
extern unsigned long late_eax(unsigned long);
#pragma aux late_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long late_ebx(unsigned long);
#pragma aux late_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long late_ecx(unsigned long);
#pragma aux late_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long late_edx(unsigned long);
#pragma aux late_edx = "" parm [edx] value [edx] modify exact [];
extern unsigned long late_esi(unsigned long);
#pragma aux late_esi = "" parm [esi] value [esi] modify exact [];
extern long late_edi(long);
#pragma aux late_edi = "" parm [edi] value [edi] modify exact [];
extern short late_ax(short);
#pragma aux late_ax = "" parm [ax] value [ax] modify exact [];
extern short late_bx(short);
#pragma aux late_bx = "" parm [bx] value [bx] modify exact [];
extern short late_cx(short);
#pragma aux late_cx = "" parm [cx] value [cx] modify exact [];
extern short late_dx(short);
#pragma aux late_dx = "" parm [dx] value [dx] modify exact [];
extern unsigned char late_ah(unsigned char);
#pragma aux late_ah = "" parm [ah] value [ah] modify exact [];

#define ADD32(a,b) ((long)((unsigned long)(a)+(unsigned long)(b)))
#define SUB32(a,b) ((long)((unsigned long)(a)-(unsigned long)(b)))
#define SHORT_AT(table, bytes) (*(volatile short *)((volatile unsigned char *)&(table)+(bytes)))
#define LONG_AT(table, bytes) (*(volatile long *)((volatile unsigned char *)&(table)+(bytes)))
#define SECTOR_AT(bytes) (*(volatile Sector *)((volatile unsigned char *)&board_late_sectors+(bytes)))
#define WALL_AT(bytes) (*(volatile Wall *)((volatile unsigned char *)&board_late_walls+(bytes)))
#define SPRITE_AT(bytes) (*(volatile Sprite *)((volatile unsigned char *)&board_late_sprites+(bytes)))

void update_board_rotation(unsigned long ecx_carry, MotionFrame frame);
#pragma aux update_board_rotation parm caller [ecx] [] modify exact [eax ebx ecx edx esi edi];
void update_board_rotation(unsigned long ecx_carry, volatile MotionFrame frame)
{
    long index, wall, point, angle, pivot_x, pivot_y, x, y;
    long rotated_y;
    unsigned long sector, row, group;
    WordHome first, width;
    AngleWord angular;

    for (index=late_edi(0); index<(long)late_eax(board_late_rotation_count);
         index=late_edi(index+1)) {
        sector=late_ebx((unsigned long)board_late_rotation_sector[index]);
        group=late_eax(late_eax(sector<<2)+sector);
        first.full=sector;
        first.low=late_bx(SECTOR_AT(group*8).wallptr);
        width.full=ecx_carry;
        width.low=late_cx(SECTOR_AT(group*8).wallnum);
        ecx_carry=late_ecx(width.full);
        frame.wall_start.full=late_ebx(first.full);

        angular.word=(unsigned short)late_ax(board_late_angle[index]);
        wall=(long)late_esi(frame.wall_start.low);
        angular.word=(unsigned short)late_ax((short)(angular.word-12U));
        group=late_ebx(first.full+ecx_carry);
        angular.byte[1]=late_ah(angular.byte[1]&7U);
        frame.wall_stop.full=group;
        board_late_angle[index]=(short)angular.word;

        for (;wall<(long)late_eax(frame.wall_stop.low);wall=(long)late_esi(wall+1)) {
            angle=(long)late_eax(board_late_angle[index]);
            point=(long)late_eax(SUB32(wall,frame.wall_start.low));
            row=late_edx((unsigned long)index<<6);
            y=(long)late_ecx(LONG_AT(board_late_point_y,row+(unsigned long)point*4));
            x=(long)late_ebx(LONG_AT(board_late_point_x,row+(unsigned long)point*4));
            pivot_y=(long)late_edx(board_late_pivot_y[index]);
            pivot_x=(long)late_eax(board_late_pivot_x[index]);
            late_rotate(pivot_x,pivot_y,x,y,(int)angle,&frame.rotation_x,&rotated_y);
            ecx_carry=(unsigned long)rotated_y;
            late_dragpoint((int)wall,frame.rotation_x,rotated_y);
        }
    }
}

#define GROUP_HOME(member) \
    block=late_eax((unsigned long)index<<8); \
    mapped.full=block; \
    mapped.low=late_ax(SHORT_AT(board_late_group_sectors,block+(unsigned long)(member)*2)); \
    sector=late_edx((unsigned long)mapped.low); \
    frame.sector_num.full=late_eax(mapped.full); \
    group=late_eax(late_eax(sector<<2)+sector); \
    first.full=sector; \
    first.low=late_dx(SECTOR_AT(group*8).wallptr); \
    width=(unsigned short)late_bx(SECTOR_AT(group*8).wallnum); \
    frame.wall_start.full=late_edx(first.full); \
    wall=(long)late_esi(frame.wall_start.low); \
    frame.wall_stop.full=late_edx(first.full+width)

/* The high half of the grouped wall-stop spill is dead. This typed model
   retains the effective signed low bound as a dword in the real frame. */
void update_board_group_motion(MotionFrame frame);
#pragma aux update_board_group_motion parm caller [] modify exact [eax ebx ecx edx esi edi];
void update_board_group_motion(volatile MotionFrame frame)
{
    long index, wall, sprite, player, delta, step, speed, pause, count, waypoint;
    long x, y, z;
    unsigned long block, offset, group, sector, width, player_word, sector_offset, sprite_offset;
    WordHome mapped, first, link;
    AngleWord tag;

    for (index=late_edi(0); index<(long)late_eax(board_late_group_count);index=late_edi(index+1)) {
        offset=late_eax((unsigned long)index<<2);
        speed=(long)late_ecx(LONG_AT(board_late_speed,offset));
        if (speed<-2 || speed>2) {
            GROUP_HOME(0);
            for (;wall<(long)late_eax(frame.wall_stop.low);wall=(long)late_esi(wall+1)) {
                block=late_eax((unsigned long)wall<<5);
                offset=late_edx((unsigned long)index<<2);
                if ((long)late_ebx(WALL_AT(block).x)<=LONG_AT(board_late_min_x,offset))
                    continue;
                if ((long)late_ebx(WALL_AT(block).y)<=LONG_AT(board_late_min_y,offset))
                    continue;
                if ((long)late_ebx(WALL_AT(block).x)>=LONG_AT(board_late_max_x,offset))
                    continue;
                if ((long)late_ebx(WALL_AT(block).y)>=LONG_AT(board_late_max_y,offset))
                    continue;
                WALL_AT(block).x=ADD32(WALL_AT(block).x,late_edx(LONG_AT(board_late_speed,offset)));
            }
            for (frame.phase_index=1;
                 (count=(long)late_eax(board_late_group_length[index]))>(long)late_ecx(frame.phase_index);
                 ++frame.phase_index) {
                GROUP_HOME(frame.phase_index);
                for (;wall<(long)late_eax(frame.wall_stop.low);) {
                    block=late_eax((unsigned long)wall<<5);
                    speed=(long)late_edx(board_late_speed[index]);
                    x=(long)late_ecx(WALL_AT(block).x);
                    x=(long)late_ecx(ADD32(x,speed));
                    wall=(long)late_esi(wall+1);
                    WALL_AT(block).x=x;
                }
                sector=late_esi((unsigned long)frame.sector_num.low);
                sprite=(long)late_esi(board_late_sector_sprite_head[sector]);
                while (sprite>=0) {
                    block=late_eax((unsigned long)sprite*sizeof(Sprite));
                    speed=(long)late_edx(board_late_speed[index]);
                    x=ADD32(SPRITE_AT(block).x,speed);
                    sprite=(long)late_esi(board_late_next_sprite[sprite]);
                    SPRITE_AT(block).x=x;
                }
            }
            link.full=(unsigned long)count;
            link.low=late_ax(board_late_first_player);
            do {
                frame.player.full=late_eax(link.full);
                offset=late_edx((unsigned long)index<<2);
                link.full=late_ecx(frame.player.full);
                if ((short)link.full<0)
                    break;
                player=(long)late_ecx((short)link.full);
                player_word=late_esi((unsigned long)player*2);
                block=late_ebx((unsigned long)index<<8);
                mapped.low=late_ax(SHORT_AT(board_late_player_sector,player_word));
                if (mapped.low!=SHORT_AT(board_late_group_sectors,block)) {
                    frame.current_player_sector=(long)late_eax((short)mapped.low);
                    sector_offset=(unsigned long)frame.current_player_sector*sizeof(Sector);
                    sector=late_ebx((unsigned long)SHORT_AT(board_late_group_sectors,block));
                    group=late_eax(late_eax(sector<<2)+sector);
                    if ((long)late_ebx(SECTOR_AT(sector_offset).floorz)!=SECTOR_AT(group*8).floorz) {
                        block=late_eax((unsigned long)player<<2);
                        x=(long)late_ecx(LONG_AT(board_late_min_x,offset));
                        if (x<LONG_AT(board_late_player_x,block) &&
                            (long)late_ebx(LONG_AT(board_late_player_y,block))>LONG_AT(board_late_min_y,offset) &&
                            (long)late_ebx(LONG_AT(board_late_player_x,block))<LONG_AT(board_late_max_x,offset) &&
                            (long)late_ebx(LONG_AT(board_late_player_y,block))<LONG_AT(board_late_max_y,offset)) {
                            speed=(long)late_edx(LONG_AT(board_late_speed,offset));
                            x=(long)late_ebx(LONG_AT(board_late_player_x,block));
                            z=(long)late_ecx(LONG_AT(board_late_player_z,block));
                            x=(long)late_ebx(ADD32(x,speed));
                            z=(long)late_ecx(ADD32(z,0x2000));
                            LONG_AT(board_late_player_x,block)=x;
                            y=(long)late_ebx(LONG_AT(board_late_player_y,block));
                            x=(long)late_edx(LONG_AT(board_late_player_x,block));
                            sprite=(long)late_eax(SHORT_AT(board_late_player_sprite,player_word));
                            (void)late_setsprite((int)sprite,x,y,z);
                            sprite=(long)late_eax(SHORT_AT(board_late_player_sprite,player_word));
                            sprite_offset=late_eax((unsigned long)sprite*sizeof(Sprite));
                            SPRITE_AT(sprite_offset).ang=(unsigned short)late_dx(SHORT_AT(board_late_player_angle,player_word));
                        }
                    }
                }
                link.full=late_eax((unsigned long)frame.player.low);
                link.low=late_ax(board_late_next_player[link.full]);
            } while (1);
            speed=(long)late_eax(LONG_AT(board_late_speed,offset));
            LONG_AT(board_late_origin,offset)=ADD32(LONG_AT(board_late_origin,offset),speed);
        }

        offset=late_eax((unsigned long)index<<2);
        frame.phase_index=(long)late_edx(LONG_AT(board_late_speed,offset));
        waypoint=(long)late_esi(LONG_AT(board_late_target_index,offset));
        block=late_edx((unsigned long)index<<5);
        delta=(long)late_esi(LONG_AT(board_late_target_position,block+(unsigned long)waypoint*4));
        speed=(long)late_edx(LONG_AT(board_late_origin,offset));
        delta=(long)late_esi(SUB32(delta,speed));
        step=(long)late_edx(delta>>4);

        if (delta>0) {
            if (delta<=4096)
                LONG_AT(board_late_speed,offset)=ADD32(step,1);
            else if ((speed=(long)late_ecx(frame.phase_index))<256)
                LONG_AT(board_late_speed,offset)=ADD32(speed,1);
        } else if (delta<0) {
            if (delta>=-4096)
                LONG_AT(board_late_speed,offset)=SUB32(step,1);
            else if ((speed=(long)late_ebx(frame.phase_index))>-256)
                LONG_AT(board_late_speed,offset)=SUB32(speed,1);
        }
        if (frame.phase_index<0 && LONG_AT(board_late_speed,offset)>=0)
            LONG_AT(board_late_speed,offset)=-1;
        if (frame.phase_index>0 && LONG_AT(board_late_speed,offset)<=0)
            LONG_AT(board_late_speed,offset)=1;

        offset=late_edx((unsigned long)index<<2);
        speed=(long)late_ebx(LONG_AT(board_late_speed,offset));
        if (speed>2 || speed<-2)
            continue;
        /* The original signed NEG wraps INT_MIN before the signed comparison. */
        if ((delta<0 ? SUB32(0,delta) : delta)>=2048)
            continue;
        pause=(long)late_esi(LONG_AT(board_late_pause,offset));
        if (pause==720 || (pause>=120 && SUB32(pause,3)<120)) {
            block=late_eax((unsigned long)index<<8);
            sector=late_edx((unsigned long)SHORT_AT(board_late_group_sectors,block));
            group=late_eax(late_eax(sector<<2)+sector);
            tag.word=(unsigned short)late_ax(SECTOR_AT(group*8).hitag);
            tag.byte[1]=late_ah(0);
            late_dispatch((int)(short)tag.word);
        }
        offset=late_eax((unsigned long)index<<2);
        pause=(long)late_edx(LONG_AT(board_late_pause,offset));
        pause=(long)late_edx(SUB32(pause,3));
        LONG_AT(board_late_pause,offset)=pause;
        if (pause>=0)
            continue;
        count=(long)late_ecx(720);
        speed=(long)late_esi(LONG_AT(board_late_speed,offset));
        LONG_AT(board_late_pause,offset)=count;
        if (speed<0) {
            waypoint=(long)late_esi(LONG_AT(board_late_target_index,offset));
            waypoint=(long)late_esi(SUB32(waypoint,1));
            LONG_AT(board_late_target_index,offset)=waypoint;
            if (waypoint<0) {
                waypoint=(long)late_edx(1);
                LONG_AT(board_late_target_index,offset)=waypoint;
                LONG_AT(board_late_speed,offset)=waypoint;
            }
        } else if (speed>0) {
            waypoint=(long)late_edx(LONG_AT(board_late_target_index,offset));
            waypoint=(long)late_edx(ADD32(waypoint,1));
            count=(long)late_ebx(LONG_AT(board_late_target_count,offset));
            LONG_AT(board_late_target_index,offset)=waypoint;
            if (waypoint>=count) {
                waypoint=(long)late_edx(SUB32(count,2));
                speed=(long)late_ecx((unsigned long)-1);
                LONG_AT(board_late_target_index,offset)=waypoint;
                LONG_AT(board_late_speed,offset)=speed;
            }
        }
    }
}
