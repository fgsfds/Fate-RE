/* Packed sprite layout: Build Engine & Tools copyright (c) 1993-1997
   Ken Silverman. See BUILDLIC.TXT. */
#pragma pack(push,1)
typedef struct {
    long x, y, z;
    short cstat, picnum;
    signed char shade;
    unsigned char pal, clipdist, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sectnum, statnum, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;
typedef union {
    unsigned long full;
    short word;
    unsigned char byte[4];
} WordHome;

/* One signed input byte per axis and a packed low-word button field. */
typedef struct {
    signed char forward, strafe, turn;
    unsigned short buttons;
} PlayerInput;
typedef struct {
    unsigned short buttons;
} PackedButtons;
#pragma pack(pop)

typedef char sprite_size[sizeof(Sprite)==44 ? 1 : -1];
typedef char player_input_size[sizeof(PlayerInput)==5 ? 1 : -1];

extern volatile signed char horizontal_forward[80], horizontal_strafe[79];
extern volatile short horizontal_run_toggle;
extern volatile short horizontal_angle[16], horizontal_sine[2048];
extern volatile short horizontal_player_sprite[16];
extern volatile unsigned char horizontal_active[16];
extern long horizontal_x[16],horizontal_y[16],horizontal_z[16];
extern short horizontal_sector[16];
extern volatile Sprite horizontal_sprites[4096];

extern long horizontal_clip(long *,long *,long *,short *,long,long,long,long,long,int);
#pragma aux horizontal_clip parm routine [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];
extern void horizontal_move_listed(int, long, long);
#pragma aux horizontal_move_listed parm [eax] [edx] [ebx] modify exact [eax ebx edx];


extern volatile signed char horizontal_turn[78];
extern volatile short horizontal_turn_index;
extern volatile unsigned short horizontal_turn_history[17];
extern long horizontal_ceiling_z,horizontal_floor_z,horizontal_ceiling_hit,horizontal_floor_hit;

extern long horizontal_push(long *,long *,long *,short *,long,long,long,int);
#pragma aux horizontal_push parm routine [eax] [edx] [ebx] [ecx] [] value [eax] modify exact [eax ebx ecx edx];
extern void horizontal_get_range(long,long,long,int,long *,long *,long *,long *,long,int);
#pragma aux horizontal_get_range parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

extern signed char horizontal_bl(signed char);
#pragma aux horizontal_bl = "" parm [bl] value [bl] modify exact [];
extern short horizontal_di(short);
#pragma aux horizontal_di = "" parm [di] value [di] modify exact [];

/* Identities constrain actual C values in the same input and output register. */
extern unsigned long horizontal_eax(unsigned long);
#pragma aux horizontal_eax = "" parm [eax] value [eax] modify exact [];
extern unsigned long horizontal_ebx(unsigned long);
#pragma aux horizontal_ebx = "" parm [ebx] value [ebx] modify exact [];
extern unsigned long horizontal_ecx(unsigned long);
#pragma aux horizontal_ecx = "" parm [ecx] value [ecx] modify exact [];
extern unsigned long horizontal_edx(unsigned long);
#pragma aux horizontal_edx = "" parm [edx] value [edx] modify exact [];
extern long horizontal_edi(long);
#pragma aux horizontal_edi = "" parm [edi] value [edi] modify exact [];
extern unsigned char horizontal_al(unsigned char);
#pragma aux horizontal_al = "" parm [al] value [al] modify exact [];
extern unsigned char horizontal_ah(unsigned char);
#pragma aux horizontal_ah = "" parm [ah] value [ah] modify exact [];
extern unsigned char horizontal_dh(unsigned char);
#pragma aux horizontal_dh = "" parm [dh] value [dh] modify exact [];
extern unsigned char horizontal_bh(unsigned char);
#pragma aux horizontal_bh = "" parm [bh] value [bh] modify exact [];
extern signed char horizontal_dl(signed char);
#pragma aux horizontal_dl = "" parm [dl] value [dl] modify exact [];
extern signed char horizontal_cl(signed char);
#pragma aux horizontal_cl = "" parm [cl] value [cl] modify exact [];
extern short vertical_ax(short);
#pragma aux vertical_ax = "" parm [ax] value [ax] modify exact [];
extern short horizontal_dx(short);
#pragma aux horizontal_dx = "" parm [dx] value [dx] modify exact [];
extern short horizontal_bx(short);
#pragma aux horizontal_bx = "" parm [bx] value [bx] modify exact [];
extern short horizontal_cx(short);
#pragma aux horizontal_cx = "" parm [cx] value [cx] modify exact [];

#define ADD32(a,b) ((long)((unsigned long)(a)+(unsigned long)(b)))
#define MUL32(a,b) ((long)((unsigned long)(a)*(unsigned long)(b)))
#define ANGLE_AT(at) (*(volatile short *)((volatile unsigned char *)&horizontal_angle+(at)))
#define SPRITE_AT(at) (*(volatile Sprite *)((volatile unsigned char *)&horizontal_sprites+(at)))

extern volatile PlayerInput entry_inputs[16];
extern volatile short entry_defer_mode_change[16],entry_force_attack_frame[16];
extern volatile long entry_hit_x[16],entry_hit_y[16];

extern long entry_esi(long);
#pragma aux entry_esi = "" parm [esi] value [esi] modify exact [];

extern volatile short mouse_delta;
extern volatile long mouse_status[16], mouse_horizon[16], mouse_special_counter;
extern volatile unsigned char mouse_special_flag;

extern unsigned char mouse_ch(unsigned char);
#pragma aux mouse_ch = "" parm [ch] value [ch] modify exact [];

/* Packed Build sector with its floor Z and lotag fields at offsets 8 and 34. */
#pragma pack(push,1)
typedef struct {
    unsigned char prefix[8];
    long floor_z;
    unsigned char before_lotag[22];
    short lotag;
    unsigned char suffix[4];
} VerticalSector;
#pragma pack(pop)
typedef char vertical_sector_size[sizeof(VerticalSector)==40 ? 1 : -1];

extern volatile VerticalSector vertical_sectors[1024];
extern volatile short vertical_timer[16], vertical_water_timer[16];
extern volatile long vertical_clock, vertical_until[16], vertical_velocity[16];
extern const char vertical_water_sound[];

extern unsigned long krand(void);
#pragma aux krand value [eax] modify exact [eax];
extern void play_positioned_sound(const char *, int, int, long *, long *, int);
#pragma aux play_positioned_sound parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

#define SUB32(a,b) ((long)((unsigned long)(a)-(unsigned long)(b)))
#define VERTICAL_WORD(array,offset) (*(volatile short *)((volatile unsigned char *)&(array)+(offset)))
#define VERTICAL_LONG(array,offset) (*(volatile long *)((volatile unsigned char *)&(array)+(offset)))

/* The game helper leaves LONG_MIN unchanged after machine NEG. */
extern long absolute_long(long);
#pragma aux absolute_long parm [eax] value [eax] modify exact [eax];

extern volatile unsigned char pose_player_mode[16];
extern volatile long board_state_5ae1c[16];
extern volatile short pose_numsectors;
extern const char pose_damage_sound[];

extern int setsprite(short, long, long, long);
#pragma aux setsprite parm [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern int adjust_player_status(short, short);
#pragma aux adjust_player_status parm [eax] [edx] value [eax] modify exact [eax edx];

/* Packed Build wall fields used by the tag-7 switch at DS 0x2310a0. */
#pragma pack(push,1)
typedef struct {
    unsigned char before_pictures[16];
    short picnum, overpicnum;
    unsigned char before_lotag[6];
    short lotag, hitag, extra;
} UseWall;
#pragma pack(pop)
typedef char use_wall_size[sizeof(UseWall)==32 ? 1 : -1];

extern volatile UseWall use_walls[8192];
extern volatile short use_held_wall[16], use_heal_timer[16];

/* The wall and sprite output addresses are inferred from neartag's ABI.
   Older assembly names near_sprite and near_wall are reversed here. */
extern volatile short use_near_sector, use_near_wall, use_near_sprite;
extern volatile long use_near_distance;
extern const char use_heal_sound[];

extern void neartag(long, long, long, int, int, volatile short *, volatile short *,
                    volatile short *, volatile long *, long, int);
#pragma aux neartag parm routine [eax] [edx] [ebx] [ecx] [] modify exact [eax ebx ecx edx];

#define USE_WALL_AT(offset) (*(volatile UseWall *)((volatile unsigned char *)&use_walls+(offset)))
/* A query returns a valid wall index or -1. The original unguarded -1
   field addresses land on these actual preceding signed sine words. */
#define USE_QUERY_WORD(offset,field,sine_index) \
    (*((offset)==(unsigned long)-32L ? &horizontal_sine[(sine_index)] : &USE_WALL_AT(offset).field))

void update_player_use(int incoming_player);
#pragma aux update_player_use parm [eax] modify exact [eax];
void update_player_use(int incoming_player)
{
    long first_player, raw_player, player, strafe, forward, scale, stride, angle, sample, dx, dy, sidestep;
    unsigned long first_input, input_at, sprite_offset, hit;
    WordHome input_bits, angle_bits;
    unsigned short hit_word,ring;
    volatile unsigned short input_home;
    volatile unsigned long angle_table_offset;
    volatile long geometry_player;
    long range_x,range_y,range_z,range_sector,ring_index,turn,turn_amount,cursor;
    unsigned long geometry_offset,sum;
    WordHome history_entry;
    volatile unsigned char *cstat;
    const volatile unsigned char *input_bytes;
    long mouse, quarter, horizon;
    unsigned long player_offset;
    unsigned char angle_high;
    unsigned long word_offset, floor_kind, sector_stride;
    long target, timer, sector, tag, ceiling, z, hit_z, until, clock, fast, velocity;
    long delta, quarter_velocity, sign, stored_velocity;
    short timer_word;
    long floor, shifted;
    long view, sprite_index;
    unsigned long mode;
    short facing, checked_sector;
    unsigned long wall_offset;
    long wall, tile, heading, tag_low;
    short held, new_tile;
    WordHome tag_bits;


    /* The caller promotes its signed player word to int in EAX. All uses of the
       carried player read that real word. Its unused high bits are irrelevant. */
    raw_player=entry_esi(incoming_player);
    first_player=horizontal_edi((short)raw_player);
    first_input=horizontal_eax(horizontal_eax((unsigned long)first_player<<2)+first_player);
    input_bytes=(const volatile unsigned char *)&entry_inputs;
    input_home=horizontal_dx(((const volatile PackedButtons *)(input_bytes+first_input+3))->buttons);

    if ((long)horizontal_edx(entry_defer_mode_change[first_player])==1) {
        short zero;
        dy=entry_hit_y[first_player];
        dx=entry_hit_x[first_player];
        hit=horizontal_clip(&horizontal_x[first_player],&horizontal_y[first_player],
                            &horizontal_z[first_player],&horizontal_sector[first_player],
                            dx,dy,128,1024,1024,0);
        entry_force_attack_frame[first_player]=(short)hit;
        horizontal_active[first_player]=1;
        sprite_offset=horizontal_eax((unsigned long)horizontal_player_sprite[0]*sizeof(Sprite));
        zero=(short)horizontal_edi(0);
        SPRITE_AT(sprite_offset).xvel=zero;
        SPRITE_AT(sprite_offset).yvel=zero;
        SPRITE_AT(sprite_offset).zvel=zero;
        goto geometry;
    }

    strafe=(long)horizontal_edx((long)horizontal_strafe[first_input]);
    forward=(long)horizontal_eax((long)horizontal_forward[first_input]);
    if (horizontal_eax((unsigned long)forward|(unsigned long)strafe)==0) {
        horizontal_active[first_player]=0;
        goto geometry;
    }

    if (horizontal_run_toggle!=0)
        scale=(long)horizontal_eax(8);
    else {
        input_bits.word=(short)input_home;
        input_bits.byte[0]=horizontal_al(0);
        input_bits.byte[1]=horizontal_ah(input_bits.byte[1]&1);
        scale=(long)horizontal_eax(4U << (input_bits.word>0));
    }

    player=(long)horizontal_ebx((short)raw_player);
    input_at=horizontal_ecx(horizontal_edx((unsigned long)player<<2)+(unsigned long)player);
    dx=0;
    forward=horizontal_dl(horizontal_forward[input_at]);
    dy=horizontal_edi(0);
    if (forward!=0) {
        angle=(long)horizontal_ebx((unsigned long)horizontal_angle[player]);
        angle=(long)horizontal_ebx(((unsigned long)angle+512UL)&2047UL);
        sample=horizontal_edi(horizontal_sine[angle]);
        forward=(long)horizontal_ebx((long)horizontal_forward[input_at]);
        stride=(long)horizontal_ebx(MUL32(forward,scale));
        dx=MUL32(stride,sample);
        angle_bits.word=horizontal_dx(horizontal_angle[player]);
        angle_bits.byte[1]=horizontal_dh(angle_bits.byte[1]&7);
        angle=(long)horizontal_edx(angle_bits.word);
        sample=horizontal_edi(horizontal_sine[angle]);
        dy=horizontal_edi(MUL32(sample,stride));
        dx>>=3;
        dy=horizontal_edi(dy>>3);
    }

    player=(long)horizontal_ebx((short)raw_player);
    input_at=horizontal_edx(horizontal_edx((unsigned long)player<<2)+(unsigned long)player);
    strafe=horizontal_cl(horizontal_strafe[input_at]);
    if (strafe!=0) {
        stride=(long)horizontal_edx(MUL32(strafe,scale));
        angle_table_offset=horizontal_ebx((unsigned long)player*2);
        angle_bits.word=horizontal_bx(ANGLE_AT(angle_table_offset));
        angle_bits.byte[1]=horizontal_bh(angle_bits.byte[1]&7);
        angle=(long)horizontal_ebx(angle_bits.word);
        sample=(long)horizontal_ebx((long)horizontal_sine[angle]);
        sidestep=(long)horizontal_ebx(MUL32(sample,stride));
        angle=(long)horizontal_eax((long)ANGLE_AT(angle_table_offset));
        angle=(long)horizontal_eax(((unsigned long)angle+1536UL)&2047UL);
        sample=(long)horizontal_eax((long)horizontal_sine[angle]);
        stride=(long)horizontal_edx(MUL32(stride,sample));
        sidestep=(long)horizontal_ebx(sidestep>>2);
        stride=(long)horizontal_edx(stride>>2);
        dx=ADD32(dx,sidestep);
        dy=horizontal_edi(ADD32(dy,stride));
    }

    player=(short)raw_player;
    hit=horizontal_ebx(horizontal_clip(&horizontal_x[player],&horizontal_y[player],
                                      &horizontal_z[player],&horizontal_sector[player],
                                      dx,dy,128,3000,5000,0));
    hit_word=(unsigned short)hit;
    /* The original velocity target is the slot at player_sprite[0]. */
    sprite_offset=horizontal_eax((unsigned long)horizontal_player_sprite[0]*sizeof(Sprite));
    if (hit_word==0) {
        SPRITE_AT(sprite_offset).xvel=horizontal_dx((short)(dx>>12));
        SPRITE_AT(sprite_offset).yvel=horizontal_dx((short)(dy>>12));
    } else {
        short zero=horizontal_cx(0);
        SPRITE_AT(sprite_offset).xvel=zero;
        SPRITE_AT(sprite_offset).yvel=zero;
        SPRITE_AT(sprite_offset).zvel=zero;
    }
    if (hit_word>=0xc000U)
        horizontal_move_listed(hit_word-0xc000U,dx,dy);
    horizontal_active[(short)raw_player]=1;


geometry:
    geometry_player=(long)horizontal_eax((short)raw_player);
    player=(short)raw_player;
    sprite_offset=horizontal_eax((unsigned long)horizontal_player_sprite[player]*sizeof(Sprite));
    geometry_offset=(unsigned long)horizontal_edi(
        (long)((unsigned long)geometry_player<<2));
    cstat=(volatile unsigned char *)&SPRITE_AT(sprite_offset).cstat;
    *cstat=(unsigned char)horizontal_dl((signed char)(*cstat&0xfe));
    (void)horizontal_push(&horizontal_x[player],&horizontal_y[player],
                          &horizontal_z[player],&horizontal_sector[player],128,1024,1024,0);
    range_sector=(long)horizontal_ecx(horizontal_sector[player]);
    range_z=(long)horizontal_ebx(*(volatile long *)((unsigned char *)&horizontal_z+geometry_offset));
    range_y=(long)horizontal_edx(*(volatile long *)((unsigned char *)&horizontal_y+geometry_offset));
    range_x=(long)horizontal_eax(*(volatile long *)((unsigned char *)&horizontal_x+geometry_offset));
    horizontal_get_range(range_x,range_y,range_z,(int)range_sector,
                         &horizontal_ceiling_z,&horizontal_floor_z,
                         &horizontal_ceiling_hit,&horizontal_floor_hit,127,0);
    sprite_offset=horizontal_eax((unsigned long)horizontal_player_sprite[player]*sizeof(Sprite));
    cstat=(volatile unsigned char *)&SPRITE_AT(sprite_offset).cstat;
    *cstat|=1;

    input_at=horizontal_eax((unsigned long)geometry_player);
    input_at=horizontal_eax(horizontal_eax(input_at<<2)+input_at);
    turn=horizontal_bl(horizontal_turn[input_at]);
    if (turn!=0) {
        turn_amount=(long)horizontal_eax(turn>0 ? 30 : -30);
        input_bits.word=(short)input_home;
        input_bits.byte[0]=(unsigned char)horizontal_dl(0);
        input_bits.byte[1]=horizontal_dh(input_bits.byte[1]&1);
        if ((long)horizontal_edx(input_bits.word)>0)
            turn_amount=(long)horizontal_eax(turn_amount>0 ? turn_amount+20 : turn_amount-20);

        ring=(unsigned short)horizontal_turn_index;
        ring=(unsigned short)horizontal_ecx((unsigned long)ring+1);
        ring_index=(long)horizontal_edx((short)ring);
        horizontal_turn_index=horizontal_cx((short)ring);
        history_entry.full=geometry_offset;
        if (ring_index>16) {
            history_entry.full=(unsigned long)horizontal_edi(0);
            horizontal_turn_index=horizontal_di((short)history_entry.full);
        }

        ring_index=(long)horizontal_edx(horizontal_turn_index);
        sum=horizontal_ecx(0);
        horizontal_turn_history[ring_index]=(unsigned short)turn_amount;
        for (cursor=horizontal_eax(0);cursor<=16;) {
            history_entry.word=horizontal_di((short)horizontal_turn_history[cursor]);
            cursor=horizontal_eax(cursor+1);
            sum=horizontal_ecx(sum+history_entry.full);
        }
        stride=(long)horizontal_ebx(17);
        turn_amount=(long)horizontal_edx((short)sum);
        turn_amount=(long)horizontal_eax(turn_amount/stride);
        player=horizontal_edi((short)raw_player);
        turn_amount=(long)horizontal_edx(turn_amount);
        angle=(long)horizontal_eax(horizontal_angle[player]);
        angle=(long)horizontal_eax(ADD32(angle,turn_amount));
        horizontal_angle[player]=(short)angle;
        ((volatile unsigned char *)&horizontal_angle[player])[1]&=7;
    } else {
        /* The index word precedes the 17 samples. Each selected sample is
           a real unsigned-short object in the existing history table. */
        for (cursor=horizontal_eax(0);cursor<=16;) {
            cursor=horizontal_eax(cursor+1);
            horizontal_turn_history[cursor-1]=(unsigned short)horizontal_ebx(0);
        }
    }

    /* Mouse turn follows the keyboard history update, even when the latter
       cleared the ring. Preserve the signed arithmetic-shift rounding. */
    mouse=(long)horizontal_edx(mouse_delta);
    quarter=(long)horizontal_ecx(mouse);
    quarter=(long)horizontal_ecx(quarter>>2);
    mouse=(long)horizontal_edx(ADD32(mouse,-quarter));
    player=(long)horizontal_ebx((short)entry_esi(raw_player));
    mouse=(long)horizontal_ecx(mouse);
    angle=(long)horizontal_edx(horizontal_angle[player]);
    angle=(long)horizontal_edx(ADD32(angle,mouse));
    horizontal_angle[player]=(short)angle;
    angle_high=mouse_ch(((volatile unsigned char *)&horizontal_angle[player])[1]);
    player_offset=horizontal_eax((unsigned long)player);
    angle_high=mouse_ch(angle_high&7);
    player_offset=horizontal_eax(player_offset<<2);
    ((volatile unsigned char *)&horizontal_angle[player])[1]=angle_high;

    if (*(volatile long *)((volatile unsigned char *)&mouse_status+player_offset)<0) {
        long zero=entry_esi(0);
        unsigned char flag=horizontal_al(1);
        mouse_special_counter=zero;
        mouse_special_flag=flag;
        return;
    }

    input_bits.word=horizontal_dx((short)input_home);
    input_bits.byte[1]=horizontal_dh(0);
    input_bits.byte[0]=(unsigned char)horizontal_dl(input_bits.byte[0]&8);
    if ((long)horizontal_edx(input_bits.word)>0) {
        horizon=horizontal_edi(*(volatile long *)((volatile unsigned char *)&mouse_horizon+player_offset));
        if (horizon>0)
            *(volatile long *)((volatile unsigned char *)&mouse_horizon+player_offset)=horizon-4;
    }

    input_bits.word=(short)horizontal_eax(input_home);
    input_bits.byte[1]=horizontal_ah(0);
    input_bits.byte[0]=horizontal_al(input_bits.byte[0]&4);
    if ((long)horizontal_eax(input_bits.word)>0) {
        player=(long)horizontal_eax((short)entry_esi(raw_player));
        player_offset=horizontal_eax((unsigned long)player<<2);
        horizon=(long)horizontal_edx(*(volatile long *)((volatile unsigned char *)&mouse_horizon+player_offset));
        if (horizon<200)
            *(volatile long *)((volatile unsigned char *)&mouse_horizon+player_offset)=(long)horizontal_ebx(horizon+4);
    }

    /* Compute the standing target, then apply the shallow-water target and
       current. The short timers and clock remain separate game state. */
    player=(long)horizontal_ebx((short)entry_esi(raw_player));
    word_offset=(unsigned long)(player+player);
    target=horizontal_edi((long)*(volatile long *)&horizontal_ceiling_hit);
    timer=(long)horizontal_eax(VERTICAL_WORD(vertical_timer,word_offset));
    target=horizontal_edi(SUB32(target,0x2400));
    timer=(long)horizontal_eax((unsigned long)timer<<8);
    sector=(long)horizontal_edx(VERTICAL_WORD(horizontal_sector,word_offset));
    target=horizontal_edi(ADD32(target,timer));
    sector_stride=horizontal_eax((unsigned long)sector);
    sector_stride=horizontal_eax(sector_stride<<2);
    sector_stride=horizontal_eax(sector_stride+(unsigned long)sector);
    tag=(long)horizontal_eax(*(volatile short *)((volatile unsigned char *)&vertical_sectors+34+sector_stride*8));
    if (tag==4) {
        floor_kind=horizontal_eax(*(volatile long *)&horizontal_floor_hit);
        floor_kind=horizontal_eax(floor_kind&0xc000UL);
        if (floor_kind!=0xc000UL) {
            target=horizontal_edi((long)*(volatile long *)&horizontal_ceiling_hit);
            player_offset=horizontal_eax((unsigned long)player);
            ceiling=(long)horizontal_edx(*(volatile long *)&horizontal_ceiling_hit);
            player_offset=horizontal_eax(player_offset<<2);
            ceiling=(long)horizontal_edx(SUB32(ceiling,0xa00));
            z=(long)horizontal_ecx(VERTICAL_LONG(horizontal_z,player_offset));
            target=horizontal_edi(SUB32(target,0x800));
            if (ceiling<=z) {
                (void)horizontal_clip(&horizontal_x[player],&horizontal_y[player],
                                      &horizontal_z[player],&horizontal_sector[player],
                                      -0xc000L,-0xc000L,128,1024,1024,0);
                timer_word=vertical_ax(VERTICAL_WORD(vertical_water_timer,word_offset));
                if (timer_word>=0) {
                    VERTICAL_WORD(vertical_water_timer,word_offset)=horizontal_dx((short)((int)timer_word-3));
                    for (;;) {
                        player=(long)horizontal_edx((short)entry_esi(raw_player));
                        word_offset=horizontal_eax((unsigned long)(player+player));
                        timer_word=horizontal_bx(VERTICAL_WORD(vertical_water_timer,word_offset));
                        if (timer_word>=0)
                            break;
                        timer=(long)horizontal_ecx(timer_word+120);
                        player_offset=horizontal_edx((unsigned long)player<<2);
                        VERTICAL_WORD(vertical_water_timer,word_offset)=(short)timer;
                        play_positioned_sound(vertical_water_sound,(krand()&127UL)+4032,256,
                            (long *)((unsigned char *)&horizontal_x+player_offset),
                            (long *)((unsigned char *)&horizontal_y+player_offset),1);
                    }
                }
            }
        }
    }

    ceiling=(long)horizontal_eax(*(volatile long *)&horizontal_ceiling_z);
    ceiling=(long)horizontal_eax(ADD32(ceiling,0x1000));
    if (target<ceiling) {
        hit_z=(long)horizontal_eax(*(volatile long *)&horizontal_ceiling_hit);
        target=horizontal_edi(*(volatile long *)&horizontal_ceiling_z);
        target=horizontal_edi(ADD32(target,hit_z));
        target=horizontal_edi(target>>1);
    }

    player=(long)horizontal_eax((short)entry_esi(raw_player));
    player_offset=horizontal_eax((unsigned long)player<<2);
    if (VERTICAL_LONG(mouse_status,player_offset)>=0) {
        input_bits.word=horizontal_dx((short)input_home);
        input_bits.byte[1]=horizontal_dh(0);
        input_bits.byte[0]=(unsigned char)horizontal_dl(input_bits.byte[0]&1);
        if ((long)horizontal_edx(input_bits.word)>0) {
            input_bits.word=horizontal_dx((short)input_home);
            clock=(long)horizontal_ecx(vertical_clock);
            input_bits.byte[0]=(unsigned char)horizontal_dl(0);
            until=(long)horizontal_ebx(VERTICAL_LONG(vertical_until,player_offset));
            input_bits.byte[1]=horizontal_dh(input_bits.byte[1]&1);
            if (until>clock) {
                velocity=VERTICAL_LONG(vertical_velocity,player_offset);
                velocity=SUB32(velocity,0xc0);
                fast=(long)horizontal_edx(input_bits.word);
                VERTICAL_LONG(vertical_velocity,player_offset)=velocity;
                if (fast!=0)
                    VERTICAL_LONG(vertical_velocity,player_offset)=(long)horizontal_edx(SUB32(velocity,0xc0));
            } else {
                ceiling=(long)horizontal_ebx(*(volatile long *)&horizontal_ceiling_hit);
                z=(long)horizontal_ecx(VERTICAL_LONG(horizontal_z,player_offset));
                ceiling=(long)horizontal_ebx(SUB32(ceiling,0x2400));
                if (ceiling<=z) {
                    fast=(long)horizontal_eax(input_bits.word);
                    target=horizontal_edi(SUB32(target,0x2000));
                    if (fast!=0)
                        target=horizontal_edi(SUB32(target,0x2000));
                }
            }
        }

        input_bits.word=(short)horizontal_eax(input_home);
        input_bits.byte[1]=horizontal_ah(0);
        input_bits.byte[0]=horizontal_al(input_bits.byte[0]&2);
        if ((long)horizontal_eax(input_bits.word)>0) {
            input_bits.word=horizontal_dx((short)input_home);
            player=(long)horizontal_eax((short)entry_esi(raw_player));
            clock=vertical_clock;
            player_offset=horizontal_eax((unsigned long)player<<2);
            input_bits.byte[0]=(unsigned char)horizontal_dl(0);
            until=(long)horizontal_ebx(VERTICAL_LONG(vertical_until,player_offset));
            input_bits.byte[1]=horizontal_dh(input_bits.byte[1]&1);
            if (until>clock) {
                velocity=(long)horizontal_ebx(VERTICAL_LONG(vertical_velocity,player_offset));
                velocity=(long)horizontal_ebx(ADD32(velocity,0xc0));
                fast=(long)horizontal_edx(input_bits.word);
                VERTICAL_LONG(vertical_velocity,player_offset)=velocity;
                if (fast!=0)
                    VERTICAL_LONG(vertical_velocity,player_offset)=(long)horizontal_ecx(ADD32(velocity,0xc0));
            } else {
                fast=(long)horizontal_eax(input_bits.word);
                target=horizontal_edi(ADD32(target,0xc00));
                if (fast!=0)
                    target=horizontal_edi(ADD32(target,0xc00));
            }
        }
    }

    player=(long)horizontal_edx((short)entry_esi(raw_player));
    player_offset=horizontal_edx((unsigned long)player<<2);
    clock=vertical_clock;
    if (clock>=VERTICAL_LONG(vertical_until,player_offset)) {
        z=VERTICAL_LONG(horizontal_z,player_offset);
        if (target>z) {
            velocity=VERTICAL_LONG(vertical_velocity,player_offset);
            VERTICAL_LONG(vertical_velocity,player_offset)=ADD32(velocity,0x60);
        } else {
            delta=(long)horizontal_ebx(target);
            delta=(long)horizontal_ebx(SUB32(delta,z));
            velocity=(long)horizontal_eax(delta);
            velocity=(long)horizontal_eax((unsigned long)velocity<<2);
            velocity=(long)horizontal_eax(SUB32(velocity,delta));
            VERTICAL_LONG(vertical_velocity,player_offset)=velocity>>5;
        }
    } else {
        quarter_velocity=(long)horizontal_eax(VERTICAL_LONG(vertical_velocity,player_offset));
        velocity=(long)horizontal_ebx(VERTICAL_LONG(vertical_velocity,player_offset));
        quarter_velocity=(long)horizontal_eax(quarter_velocity>>2);
        velocity=(long)horizontal_ebx(SUB32(velocity,quarter_velocity));
        VERTICAL_LONG(vertical_velocity,player_offset)=velocity;
        sign=(velocity>0)-(velocity<0);
        stored_velocity=VERTICAL_LONG(vertical_velocity,player_offset);
        VERTICAL_LONG(vertical_velocity,player_offset)=SUB32(stored_velocity,sign);
    }

    /* Integrate the current player's Z, then clamp against its sector floor. */
    player=(long)horizontal_edx((short)entry_esi(raw_player));
    player_offset=horizontal_eax((unsigned long)player);
    player_offset=horizontal_eax(player_offset<<2);
    velocity=(long)horizontal_ebx(VERTICAL_LONG(vertical_velocity,player_offset));
    z=(long)horizontal_ecx(VERTICAL_LONG(horizontal_z,player_offset));
    z=(long)horizontal_ecx(ADD32(z,velocity));
    sector=(long)horizontal_ebx(VERTICAL_WORD(horizontal_sector,(unsigned long)player*2));
    sector_stride=horizontal_edx((unsigned long)sector);
    sector_stride=horizontal_edx(sector_stride<<2);
    sector_stride=horizontal_edx(sector_stride+(unsigned long)sector);
    sector_stride=horizontal_edx(sector_stride<<3);
    floor=horizontal_edi(
        ((volatile VerticalSector *)((volatile unsigned char *)&vertical_sectors+sector_stride))->floor_z);
    VERTICAL_LONG(horizontal_z,player_offset)=z;
    if (z>floor)
        VERTICAL_LONG(horizontal_z,player_offset)=(long)horizontal_edx(SUB32(floor,0x400));

    /* The hit vector, defer flag and timer are the first slots here. They
       remain separate from the current player's Z integration above. */
    if (entry_hit_x[0]!=0 || entry_hit_y[0]!=0) {
        short deferred=(short)horizontal_edx(1);
        shifted=(long)horizontal_eax(entry_hit_x[0]);
        entry_defer_mode_change[0]=deferred;
        shifted=(long)horizontal_eax(shifted>>3);
        dx=(long)horizontal_edx(entry_hit_x[0]);
        dx=(long)horizontal_edx(SUB32(dx,shifted));
        shifted=(long)horizontal_eax(entry_hit_y[0]);
        dy=(long)horizontal_ebx(entry_hit_y[0]);
        shifted=(long)horizontal_eax(shifted>>3);
        entry_hit_x[0]=dx;
        dy=(long)horizontal_ebx(SUB32(dy,shifted));
        dx=(long)horizontal_eax(dx);
        entry_hit_y[0]=dy;
        if (absolute_long(dx)<0x1000)
            entry_hit_x[0]=(long)horizontal_ecx(0);
        if (absolute_long(entry_hit_y[0])<0x1000)
            entry_hit_y[0]=horizontal_edi(0);
        vertical_timer[0]=(short)horizontal_ebx(0);
    } else if (absolute_long(vertical_velocity[0])<0x14) {
        short no_defer=(short)horizontal_edi(0);
        short no_timer=(short)horizontal_eax(0);
        entry_defer_mode_change[0]=no_defer;
        vertical_timer[0]=no_timer;
    }

    /* Apply the live range and floor limits in their original order. */
    player=(long)horizontal_eax((short)entry_esi(raw_player));
    ceiling=(long)horizontal_edx(*(volatile long *)&horizontal_ceiling_hit);
    player_offset=horizontal_eax((unsigned long)player<<2);
    ceiling=(long)horizontal_edx(SUB32(ceiling,0x400));
    if (ceiling<VERTICAL_LONG(horizontal_z,player_offset)) {
        VERTICAL_LONG(horizontal_z,player_offset)=ceiling;
        VERTICAL_LONG(vertical_velocity,player_offset)=(long)horizontal_edx(0);
    }

    player=(long)horizontal_eax((short)entry_esi(raw_player));
    ceiling=(long)horizontal_edx(*(volatile long *)&horizontal_ceiling_z);
    player_offset=horizontal_eax((unsigned long)player<<2);
    ceiling=(long)horizontal_edx(ADD32(ceiling,0x400));
    if (ceiling>VERTICAL_LONG(horizontal_z,player_offset)) {
        long stopped=(long)horizontal_ecx(0);
        VERTICAL_LONG(horizontal_z,player_offset)=ceiling;
        VERTICAL_LONG(vertical_velocity,player_offset)=stopped;
    }

    /* The pre-callback player sector names a valid Build sector. */
    player=(long)horizontal_edx((short)entry_esi(raw_player));
    sector=(long)horizontal_ebx(VERTICAL_WORD(horizontal_sector,(unsigned long)player*2));
    sector_stride=horizontal_eax((unsigned long)sector);
    sector_stride=horizontal_eax(sector_stride<<2);
    sector_stride=horizontal_eax(sector_stride+(unsigned long)sector);
    floor=(long)horizontal_ebx(VERTICAL_LONG(vertical_sectors,sector_stride*8+8));
    player_offset=horizontal_eax((unsigned long)player);
    player_offset=horizontal_eax(player_offset<<2);
    floor=(long)horizontal_ebx(SUB32(floor,0x400));
    if (floor<VERTICAL_LONG(horizontal_z,player_offset))
        VERTICAL_LONG(horizontal_z,player_offset)=floor;

    /* This per-player board value is interpolated in the frame renderer. */
    player=(long)horizontal_eax((short)entry_esi(raw_player));
    mode=horizontal_edx((unsigned long)pose_player_mode[player]);
    if (mode!=3) {
        input_bits.word=horizontal_dx((short)input_home);
        input_bits.byte[1]=horizontal_dh(0);
        input_bits.byte[0]=(unsigned char)horizontal_dl(input_bits.byte[0]&0x20);
        if ((long)horizontal_edx(input_bits.word)>0) {
            player_offset=horizontal_eax((unsigned long)player<<2);
            view=VERTICAL_LONG(board_state_5ae1c,player_offset);
            if (view>0x30) {
                shifted=(long)horizontal_edx(view);
                view=(long)horizontal_ebx(view);
                shifted=(long)horizontal_edx(shifted>>4);
                view=(long)horizontal_ebx(SUB32(view,shifted));
                VERTICAL_LONG(board_state_5ae1c,player_offset)=view;
            }
        }

        input_bits.word=(short)horizontal_eax(input_home);
        input_bits.byte[1]=horizontal_ah(0);
        input_bits.byte[0]=horizontal_al(input_bits.byte[0]&0x10);
        if ((long)horizontal_eax(input_bits.word)>0) {
            player=(long)horizontal_eax((short)entry_esi(raw_player));
            player_offset=horizontal_eax((unsigned long)player<<2);
            view=(long)horizontal_ecx(VERTICAL_LONG(board_state_5ae1c,player_offset));
            if (view<0x1000) {
                shifted=(long)horizontal_edx(view);
                shifted=(long)horizontal_edx(shifted>>4);
                VERTICAL_LONG(board_state_5ae1c,player_offset)=horizontal_edi(ADD32(view,shifted));
            }
        }
    }

    player=(long)horizontal_eax((short)entry_esi(raw_player));
    player_offset=(unsigned long)player<<2;
    word_offset=(unsigned long)horizontal_edi(player+player);
    z=(long)horizontal_ecx(VERTICAL_LONG(horizontal_z,player_offset));
    range_y=(long)horizontal_ebx(VERTICAL_LONG(horizontal_y,player_offset));
    range_x=(long)horizontal_edx(VERTICAL_LONG(horizontal_x,player_offset));
    sprite_index=(long)horizontal_eax(VERTICAL_WORD(horizontal_player_sprite,word_offset));
    z=(long)horizontal_ecx(ADD32(z,0x2000));
    (void)setsprite((short)sprite_index,range_x,range_y,z);

    /* Reload mapping and angle after the callback before testing status. */
    sprite_index=(long)horizontal_eax(VERTICAL_WORD(horizontal_player_sprite,word_offset));
    sprite_offset=horizontal_eax((unsigned long)sprite_index*sizeof(Sprite));
    facing=horizontal_dx(VERTICAL_WORD(horizontal_angle,word_offset));
    SPRITE_AT(sprite_offset).angle=facing;
    if (VERTICAL_LONG(mouse_status,player_offset)<0)
        goto use_phase;

    checked_sector=horizontal_cx(VERTICAL_WORD(horizontal_sector,word_offset));
    if (checked_sector<0 || checked_sector>=pose_numsectors) {
        player=horizontal_edi((short)entry_esi(raw_player));
        player_offset=horizontal_eax((unsigned long)player);
        player_offset=horizontal_eax(player_offset<<2);
        play_positioned_sound(pose_damage_sound,(krand()&127UL)+4032,64,
            (long *)((unsigned char *)&horizontal_x+player_offset),
            (long *)((unsigned char *)&horizontal_y+player_offset),1);
    } else {
        ceiling=(long)horizontal_eax(*(volatile long *)&horizontal_ceiling_z);
        hit_z=(long)horizontal_edx(*(volatile long *)&horizontal_ceiling_hit);
        ceiling=(long)horizontal_eax(ADD32(ceiling,0x800));
        if (ceiling<=hit_z)
            goto use_phase;
        play_positioned_sound(pose_damage_sound,(krand()&127UL)+4032,64,
            (long *)((unsigned char *)&horizontal_x+player_offset),
            (long *)((unsigned char *)&horizontal_y+player_offset),1);
    }
    (void)adjust_player_status((short)player,-3);

use_phase:
    /* Any nonnegative held index was previously obtained from the wall table. */
    player=(long)horizontal_eax((short)entry_esi(raw_player));
    if (use_held_wall[player]>=0 && mouse_status[player]>=0) {
        wall=(long)horizontal_eax(use_near_wall);
        wall_offset=horizontal_eax((unsigned long)wall<<5);
        tag=(long)horizontal_eax(USE_QUERY_WORD(wall_offset,lotag,2045));
        if (tag==7) {
            input_bits.word=(short)horizontal_eax(input_home);
            input_bits.byte[0]=horizontal_al(0);
            input_bits.byte[1]=horizontal_ah(input_bits.byte[1]&4);
            if ((long)horizontal_eax(input_bits.word)!=0)
                goto query_use;
        }

        player=(long)horizontal_eax((short)entry_esi(raw_player));
        wall=(long)horizontal_eax(use_held_wall[player]);
        wall_offset=horizontal_eax((unsigned long)wall<<5);
        tile=(long)horizontal_edx(USE_WALL_AT(wall_offset).overpicnum);
        if (tile==91)
            USE_WALL_AT(wall_offset).overpicnum=90;
        else {
            tile=(long)horizontal_edx(USE_WALL_AT(wall_offset).picnum);
            if (tile==91)
                USE_WALL_AT(wall_offset).picnum=90;
        }
        player=(long)horizontal_eax((short)entry_esi(raw_player));
        use_held_wall[player]=-1;
    }

query_use:
    input_bits.word=(short)horizontal_eax(input_home);
    input_bits.byte[0]=horizontal_al(0);
    input_bits.byte[1]=horizontal_ah(input_bits.byte[1]&4);
    if ((long)horizontal_eax(input_bits.word)<=0)
        return;

    player=(long)horizontal_eax((short)entry_esi(raw_player));
    word_offset=(unsigned long)horizontal_edi(player+player);
    range_z=(long)horizontal_ebx(VERTICAL_LONG(horizontal_z,(unsigned long)player*4));
    heading=(long)horizontal_edx(VERTICAL_WORD(horizontal_angle,word_offset));
    range_sector=(long)horizontal_ecx(VERTICAL_WORD(horizontal_sector,word_offset));
    range_y=(long)horizontal_edx(VERTICAL_LONG(horizontal_y,(unsigned long)player*4));
    range_x=(long)horizontal_eax(VERTICAL_LONG(horizontal_x,(unsigned long)player*4));
    neartag(range_x,range_y,range_z,(int)range_sector,(int)heading,&use_near_sector,
            &use_near_wall,&use_near_sprite,&use_near_distance,1024,3);

    sector=(long)horizontal_eax(use_near_sector);
    if (sector==-1) {
        /* The current sector is valid when used as a fallback table index. */
        sector=(long)horizontal_eax(VERTICAL_WORD(horizontal_sector,word_offset));
        sector_stride=horizontal_edx((unsigned long)sector);
        sector_stride=horizontal_edx(sector_stride<<2);
        sector_stride=horizontal_edx(sector_stride+(unsigned long)sector);
        tag_bits.word=horizontal_bx(VERTICAL_WORD(vertical_sectors,sector_stride*8+36));
        tag_bits.byte[1]=horizontal_bh(0);
        tag=(long)horizontal_edx(VERTICAL_WORD(vertical_sectors,sector_stride*8+34));
        tag_low=(long)horizontal_ebx(tag_bits.word);
        if (horizontal_edx((unsigned long)tag|(unsigned long)tag_low)!=0)
            use_near_sector=(short)sector;
    }

    wall=(long)horizontal_eax(use_near_wall);
    wall_offset=horizontal_eax((unsigned long)wall<<5);
    tag=(long)horizontal_edx(USE_QUERY_WORD(wall_offset,lotag,2045));
    if (tag!=7)
        return;

    tile=(long)horizontal_edx(USE_QUERY_WORD(wall_offset,overpicnum,2041));
    if (tile==90) {
        player=horizontal_edi((short)entry_esi(raw_player));
        player_offset=horizontal_eax((unsigned long)player);
        player_offset=horizontal_eax(player_offset<<2);
        play_positioned_sound(use_heal_sound,(krand()&127UL)+4032,256,
            (long *)((unsigned char *)&horizontal_x+player_offset),
            (long *)((unsigned char *)&horizontal_y+player_offset),1);
        new_tile=(short)horizontal_ecx(91);
        wall=(long)horizontal_eax(use_near_wall);
        held=horizontal_dx(use_near_wall);
        wall_offset=horizontal_eax((unsigned long)wall<<5);
        use_held_wall[player]=held;
        USE_QUERY_WORD(wall_offset,overpicnum,2041)=new_tile;
    } else {
        tile=(long)horizontal_eax(USE_QUERY_WORD(wall_offset,picnum,2040));
        if (tile==90) {
            player=horizontal_edi((short)entry_esi(raw_player));
            player_offset=horizontal_eax((unsigned long)player);
            player_offset=horizontal_eax(player_offset<<2);
            play_positioned_sound(use_heal_sound,(krand()&127UL)+4032,256,
                (long *)((unsigned char *)&horizontal_x+player_offset),
                (long *)((unsigned char *)&horizontal_y+player_offset),1);
            new_tile=(short)horizontal_ebx(91);
            wall=(long)horizontal_eax(use_near_wall);
            held=horizontal_dx(use_near_wall);
            wall_offset=horizontal_eax((unsigned long)wall<<5);
            use_held_wall[player]=held;
            USE_QUERY_WORD(wall_offset,picnum,2040)=new_tile;
        }
    }

    player=(long)horizontal_eax((short)entry_esi(raw_player));
    word_offset=horizontal_eax((unsigned long)(player+player));
    if (VERTICAL_WORD(use_held_wall,word_offset)<0)
        return;
    timer_word=horizontal_dx(VERTICAL_WORD(use_heal_timer,word_offset));
    timer_word=horizontal_dx((short)((int)timer_word-3));
    player=horizontal_edi((short)entry_esi(raw_player));
    VERTICAL_WORD(use_heal_timer,word_offset)=timer_word;

    for (;;) {
        word_offset=horizontal_eax((unsigned long)(player+player));
        timer_word=horizontal_bx(VERTICAL_WORD(use_heal_timer,word_offset));
        if (timer_word>=0)
            break;
        timer=(long)horizontal_ecx(timer_word);
        player_offset=horizontal_edx((unsigned long)player);
        timer=(long)horizontal_ecx(timer+120);
        player_offset=horizontal_edx(player_offset<<2);
        VERTICAL_WORD(use_heal_timer,word_offset)=(short)timer;
        play_positioned_sound(use_heal_sound,(krand()&127UL)+4032,256,
            (long *)((unsigned char *)&horizontal_x+player_offset),
            (long *)((unsigned char *)&horizontal_y+player_offset),1);
        (void)adjust_player_status((short)player,2);
    }
}
