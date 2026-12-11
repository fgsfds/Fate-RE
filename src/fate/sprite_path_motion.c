/* Movement compiler context. Arithmetic follows the 32-bit Watcom target. */
typedef unsigned long Dword;
typedef struct {
    long x, y, z;
    short cstat, tile;
    signed char shade;
    unsigned char palette, clip_distance, filler, xrepeat, yrepeat;
    signed char xoffset, yoffset;
    short sector, status, angle, owner, xvel, yvel, zvel, lotag, hitag, extra;
} Sprite;
extern Sprite movement_sprites[];
extern short sprite_actor_index[], avoidance_angle_offset[], avoidance_steps[];
extern unsigned char blocked_steps[];
extern long ticks_per_step, sector_floor_z[], actor_z_offset[];
extern short sine_table[], tile_height[], sector_lotag[];
extern unsigned long random_value(void);
#pragma aux random_value parm [] value [eax] modify exact [eax];
extern long get_angle(long, long);
#pragma aux get_angle "getangle_" parm [eax] [edx] value [eax] modify exact [eax];
extern long absolute_long(long);
#pragma aux absolute_long parm [eax] value [eax] modify exact [eax];
extern void update_sector(long, long, short *);
#pragma aux update_sector "updatesector_" parm [eax] [edx] [ebx] modify exact [eax ebx edx];
extern int cansee(long,long,long,int,long,long,long,int);
#pragma aux cansee parm routine [eax] [edx] [ebx] [ecx] value [eax] modify exact [eax ebx ecx edx];
extern void clipmove(long *,long *,long *,short *,long,long,long,long,long,int);
#pragma aux clipmove parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
extern void change_sprite_sector(int,int);
#pragma aux change_sprite_sector parm [eax] [edx] modify exact [eax ebx ecx edx];
#define ADD(a,b) ((long)((Dword)(a)+(Dword)(b)))
#define SUB(a,b) ((long)((Dword)(a)-(Dword)(b)))
#define MUL(a,b) ((long)((Dword)(a)*(Dword)(b)))
#define SHIFT(a,n) ((long)((Dword)(a)<<(n)))
#define FLOOR(s) sector_floor_z[(long)(short)(s)*10]
#define LOTAG(s) sector_lotag[(long)(short)(s)*20]
typedef union {
    short value;
    long storage;
} MovementSector;

typedef struct {
    long z, y, x, target_y, probe_x;
    short probe_sector, probe_padding;
    MovementSector sector;
    long first_visible;
    unsigned char move_scale;
} MovementFrame;
typedef union {
    unsigned long word;
    struct { unsigned char low, high; } byte;
} RandomWord;

extern long movement_product_ebx(long);
#pragma aux movement_product_ebx = "" parm [ebx] value [ebx] modify exact [];
extern long movement_sector_tag_eax(long);
#pragma aux movement_sector_tag_eax = "" parm [eax] value [eax] modify exact [];
void move_sprite_toward_target(int,long,long,unsigned char);
#pragma aux move_sprite_toward_target parm [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
void move_sprite_toward_target(int sprite_raw,long target_x,long target_y,unsigned char scale)
{
    MovementFrame frame;
    Sprite *sprite;
    short actor, angle;
    long xstep, ystep, delta;
    union { long probe_y, sector_lotag_probe; } movement_temp;
    short second_visible;
    RandomWord random;
    frame.target_y = target_y;
    frame.move_scale = scale;
    sprite = movement_sprites + (short)sprite_raw;
    actor = sprite_actor_index[(short)sprite_raw];
    if (avoidance_angle_offset[actor] == 0) {
        angle = (short)get_angle(SUB(target_x,sprite->x), SUB(frame.target_y,sprite->y));
        angle &= 2047;
        sprite->angle = angle;
        xstep = MUL(SHIFT(movement_product_ebx(MUL(sine_table[(angle+512)&2047],ticks_per_step)),2), frame.move_scale);
        ystep = MUL(SHIFT(MUL(sine_table[angle],ticks_per_step),2), frame.move_scale);
        frame.sector.value = sprite->sector;
        frame.x = sprite->x;
        frame.y = sprite->y;
        frame.z = sprite->z;
        delta = SUB(target_x,frame.x);
        if (absolute_long(xstep >> 14) > absolute_long(delta))
            xstep = SHIFT(delta,14);
        delta = SUB(frame.target_y,frame.y);
        if (absolute_long(ystep >> 14) > absolute_long(delta))
            ystep = SHIFT(delta,14);
        clipmove(&frame.x,&frame.y,&frame.z,&frame.sector.value,xstep,ystep,
                 (long)sprite->clip_distance*4,7296,1000,0);
        if (absolute_long(SUB(sprite->x,frame.x)) < SHIFT(ticks_per_step,3) &&
            absolute_long(SUB(sprite->y,frame.y)) < SHIFT(ticks_per_step,3))
            ++blocked_steps[actor];
        else
            blocked_steps[actor] = 0;
        if (blocked_steps[actor] >= 2) {
            angle = sprite->angle;
            frame.probe_x = ADD(sprite->x, sine_table[angle&2047] / 32);
            movement_temp.probe_y = ADD(sprite->y, sine_table[(angle+1536)&2047] / 32);
            update_sector(frame.probe_x,movement_temp.probe_y,&frame.probe_sector);
            frame.first_visible = 0;
            if (frame.probe_sector >= 0)
                frame.first_visible = cansee(sprite->x,sprite->y,sprite->z,sprite->sector,
                    frame.probe_x,movement_temp.probe_y,sprite->z,frame.probe_sector);
            angle = sprite->angle;
            frame.probe_x = ADD(sprite->x, sine_table[(angle+1024)&2047] / 32);
            movement_temp.probe_y = ADD(sprite->y, sine_table[(angle+512)&2047] / 32);
            update_sector(frame.probe_x,movement_temp.probe_y,&frame.probe_sector);
            second_visible = 0;
            if (frame.probe_sector >= 0)
                second_visible = (short)cansee(sprite->x,sprite->y,sprite->z,sprite->sector,
                    frame.probe_x,movement_temp.probe_y,sprite->z,frame.probe_sector);
            if (second_visible == (short)frame.first_visible) {
                if ((random_value()&1) == 1)
                    goto negative_offset;
            } else if ((short)frame.first_visible == 1) {
negative_offset:
                random.word = random_value();
                random.byte.high &= 1;
                random.byte.high += 5;
                goto store_offset;
            }
            random.word = random_value();
            random.byte.high &= 1;
            ++random.byte.high;
store_offset:
            random.byte.high &= 7;
            avoidance_angle_offset[actor] = (short)random.word;
            avoidance_steps[actor] = 0;
        }
    }
    if (avoidance_angle_offset[actor] != 0) {
        avoidance_steps[actor] = (short)((unsigned short)avoidance_steps[actor] + 1);
        if (avoidance_steps[actor] >= 24 / ADD(ticks_per_step,1))
            avoidance_angle_offset[actor] = 0;
        frame.sector.value = sprite->sector;
        frame.x = sprite->x;
        frame.y = sprite->y;
        frame.z = sprite->z;
        angle = (short)ADD(sprite->angle, avoidance_angle_offset[actor]);
        xstep = MUL(SHIFT(movement_product_ebx(MUL(sine_table[(angle+512)&2047],ticks_per_step)),2),frame.move_scale);
        ystep = MUL(SHIFT(MUL(sine_table[angle&2047],ticks_per_step),2),frame.move_scale);
        clipmove(&frame.x,&frame.y,&frame.z,&frame.sector.value,xstep,ystep,
                 (long)sprite->clip_distance*4,7296,1000,0);
        movement_temp.sector_lotag_probe =
            movement_sector_tag_eax((long)LOTAG(frame.sector.value));
        if (movement_temp.sector_lotag_probe==4 || movement_temp.sector_lotag_probe==256)
            frame.sector.storage = -1L;
    }
    if (frame.sector.value >= 0) {
        sprite->x = frame.x;
        sprite->y = frame.y;
        sprite->z = SUB(ADD(FLOOR(frame.sector.value),actor_z_offset[actor]),
                        SHIFT(MUL(tile_height[sprite->tile],sprite->yrepeat),1));
        if (frame.sector.value != sprite->sector && frame.sector.value >= 0)
            change_sprite_sector((short)sprite_raw,frame.sector.value);
    }
}

#pragma code_seg("MVDIV32")
long movement_divide_32(long);
#pragma aux movement_divide_32 parm [edx] value [eax] modify exact [eax edx];
long movement_divide_32(long value)
{
    return value / 32;
}

#pragma code_seg("MVINPUT")
extern long movement_input_y(void);
#pragma aux movement_input_y = "" value [ebx] modify exact [];
extern unsigned char movement_input_scale(void);
#pragma aux movement_input_scale = "" value [cl] modify exact [];
extern Sprite *movement_live_sprite(void);
#pragma aux movement_live_sprite = "" value [esi] modify exact [];

void movement_store_inputs(volatile MovementFrame);
#pragma aux movement_store_inputs modify exact [];
void movement_store_inputs(volatile MovementFrame frame)
{
    frame.target_y = movement_input_y();
    frame.move_scale = movement_input_scale();
}

long movement_original_x(void);
#pragma aux movement_original_x value [eax] modify exact [eax];
long movement_original_x(void)
{
    return movement_live_sprite()->x;
}

#pragma code_seg("MVXVEL")
long movement_x_velocity(long, long, MovementFrame);
#pragma aux movement_x_velocity parm [eax] [edx] value [ebx] modify exact [ebx ecx];
long movement_x_velocity(long angle, long ticks, MovementFrame frame)
{
    return ((Dword)movement_product_ebx((Dword)sine_table[((Dword)angle + 512) & 2047] *
             (Dword)ticks) << 2) * frame.move_scale;
}


#pragma code_seg("MVYVEL")
extern long movement_product_edx(long);
#pragma aux movement_product_edx = "" parm [edx] value [edx] modify exact [];
long movement_y_velocity(long, long);
#pragma aux movement_y_velocity parm [eax] [ecx] value [edx] modify exact [edx];
long movement_y_velocity(long angle, long scale)
{
    return ((Dword)movement_product_edx(sine_table[angle]) * (Dword)ticks_per_step << 2) * (Dword)scale;
}

#pragma code_seg("MVAX")
long movement_avoidance_x(long,long,MovementFrame);
#pragma aux movement_avoidance_x parm [eax] [edx] value [ebx] modify exact [ebx ecx];
long movement_avoidance_x(long angle,long ticks,MovementFrame frame)
{
    return ((Dword)movement_product_ebx(
        (Dword)*(short *)((char *)&sine_table + movement_product_ebx(
            movement_product_ebx(((Dword)angle+512)&2047)*2)) *
        (Dword)ticks) << 2) * frame.move_scale;
}
#pragma code_seg("MVAY")
extern long movement_saved_ticks(void);
#pragma aux movement_saved_ticks = "" value [ebp] modify exact [];
long movement_avoidance_y(long,long);
#pragma aux movement_avoidance_y parm [eax] [ecx] value [edx] modify exact [edx];
long movement_avoidance_y(long angle,long scale)
{
    return ((Dword)movement_product_edx(
        *(short *)((char *)&sine_table + movement_product_edx(
            movement_product_edx((Dword)angle&2047)*2))) *
        (Dword)movement_saved_ticks() << 2) * (Dword)scale;
}

#pragma code_seg("MVNEG")
unsigned long movement_negative_offset(unsigned long);
#pragma aux movement_negative_offset parm [eax] value [eax] modify exact [eax];
unsigned long movement_negative_offset(unsigned long input)
{
 RandomWord random;
 random.word=input;
 random.byte.high &= 1;
 random.byte.high += 5;
 return random.word;
}
#pragma code_seg("MVPOS")
unsigned long movement_positive_offset(unsigned long);
#pragma aux movement_positive_offset parm [eax] value [eax] modify exact [eax];
unsigned long movement_positive_offset(unsigned long input)
{
 RandomWord random;
 random.word=input;
 random.byte.high &= 1;
 ++random.byte.high;
 return random.word;
}
#pragma code_seg("MVMASK")
unsigned long movement_mask_offset(unsigned long);
#pragma aux movement_mask_offset parm [eax] value [eax] modify exact [eax];
unsigned long movement_mask_offset(unsigned long input)
{
 RandomWord random;
 random.word=input;
 random.byte.high &= 7;
 return random.word;
}
#pragma code_seg("MVRESET")
extern long movement_zero_ecx(long);
#pragma aux movement_zero_ecx = "" parm [ecx] value [ecx] modify exact [];
void movement_reset_steps(short);
#pragma aux movement_reset_steps parm [edi] modify exact [eax ecx];
void movement_reset_steps(short actor)
{
 avoidance_steps[actor]=(short)movement_zero_ecx(0);
}

#pragma code_seg("MVCLEAR")
extern short avoidance_angle_offset[];
void movement_clear_offset(unsigned long);
#pragma aux movement_clear_offset parm [ebx] modify exact [ecx];
void movement_clear_offset(unsigned long byte_offset)
{
 *(short *)((char *)&avoidance_angle_offset+byte_offset)=(short)movement_zero_ecx(0);
}
#pragma code_seg("MVDURATION")
extern long movement_divisor(void);
#pragma aux movement_divisor = "" value [ebp] modify exact [];
long movement_duration(long);
#pragma aux movement_duration parm [eax] value [eax] modify exact [eax edx];
long movement_duration(long numerator)
{
 return numerator / movement_divisor();
}

#pragma code_seg("MVCLIP")
void movement_clip_frame(long,long,MovementFrame);
#pragma aux movement_clip_frame parm [ebx] [edx] modify exact [eax ebx ecx edx];
void movement_clip_frame(long xstep,long ystep,MovementFrame frame)
{
 clipmove(&frame.x,&frame.y,&frame.z,&frame.sector.value,xstep,ystep,
          (long)movement_live_sprite()->clip_distance*4,7296,1000,0);
}

#pragma code_seg("MVPROBE")
long movement_update_probe(long,long,MovementFrame);
#pragma aux movement_update_probe parm [eax] [edx] value [eax] modify exact [eax ebx edx];
long movement_update_probe(long x,long y,MovementFrame frame)
{
 frame.probe_x=x;
 update_sector(x,y,&frame.probe_sector);
 return frame.probe_x;
}
