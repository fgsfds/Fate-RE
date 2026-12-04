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

void update_player_mouse(int incoming_player);
#pragma aux update_player_mouse parm [eax] modify exact [eax];
void update_player_mouse(int incoming_player)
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
}



