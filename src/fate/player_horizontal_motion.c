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

/* The real caller-cleaned suffix begins at ESP+4. The remaining owner
   slots are reused for player-index and positional-sound temporaries. */
typedef struct {
    long sound_y;
    long geometry_player_or_sound_x;
    long attachment_player;
    unsigned long angle_table_offset;
    long use_target_tile;
    WordHome input;
} MotionFrame;
#pragma pack(pop)

typedef char sprite_size[sizeof(Sprite)==44 ? 1 : -1];
typedef char motion_frame_size[sizeof(MotionFrame)==24 ? 1 : -1];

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

void update_horizontal_motion(unsigned long first_input, unsigned long raw_player,
                              long first_player, MotionFrame frame);
#pragma aux update_horizontal_motion parm caller [eax] [esi] [edi] [] modify exact [eax ebx ecx edx edi];
void update_horizontal_motion(unsigned long first_input, unsigned long raw_player,
                              long first_player, volatile MotionFrame frame)
{
    long player, strafe, forward, scale, stride, angle, sample, dx, dy, sidestep;
    unsigned long input_at, sprite_offset, hit;
    WordHome input_bits, angle_bits;
    unsigned short hit_word;

    strafe=(long)horizontal_edx((long)horizontal_strafe[first_input]);
    forward=(long)horizontal_eax((long)horizontal_forward[first_input]);
    if (horizontal_eax((unsigned long)forward|(unsigned long)strafe)==0) {
        horizontal_active[first_player]=0;
        return;
    }

    if (horizontal_run_toggle!=0)
        scale=(long)horizontal_eax(8);
    else {
        input_bits.full=frame.input.full;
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
        frame.angle_table_offset=horizontal_ebx((unsigned long)player*2);
        angle_bits.word=horizontal_bx(ANGLE_AT(frame.angle_table_offset));
        angle_bits.byte[1]=horizontal_bh(angle_bits.byte[1]&7);
        angle=(long)horizontal_ebx(angle_bits.word);
        sample=(long)horizontal_ebx((long)horizontal_sine[angle]);
        sidestep=(long)horizontal_ebx(MUL32(sample,stride));
        angle=(long)horizontal_eax((long)ANGLE_AT(frame.angle_table_offset));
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
}
