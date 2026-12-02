/* Isolated live fields from the water-current setup. World table offsets
   use the actual current player in the range 0 through 15. */
extern volatile short vertical_water_hit_timer[16], vertical_water_timer[16];
extern short vertical_water_player_sector[16];
extern long vertical_water_player_x[16], vertical_water_player_y[16], vertical_water_player_z[16];

/* These are the actual owner homes through the sector-pointer scratch. */
typedef struct {
    long positioned_y, positioned_x, geometry_player, sprite_player;
    short *sector_pointer;
} WaterFrameHomes;

typedef struct {
    long ceiling_clearance, floor_clearance, clip_type;
    WaterFrameHomes owner;
} WaterSaveSuffix;

typedef struct {
    long radius, ceiling_clearance, floor_clearance, clip_type;
    WaterFrameHomes owner;
} WaterReadSuffix;

typedef char water_save_size[sizeof(WaterSaveSuffix)==32 ? 1 : -1];
typedef char water_read_size[sizeof(WaterReadSuffix)==36 ? 1 : -1];

/* The owner uses EBP as the byte offset to the player's short slots. */
extern unsigned long vertical_water_ebp(void);
#pragma aux vertical_water_ebp = "" value [ebp] modify exact [];

#define WATER_SHORT(array) (*(volatile short *)((volatile unsigned char *)&(array)+vertical_water_ebp()))

unsigned long vertical_water_word_offset(unsigned long player);
#pragma aux vertical_water_word_offset parm [ebx] value [ebp];
unsigned long vertical_water_word_offset(unsigned long player)
{
    return player*2;
}

long vertical_water_read_hit_timer(void);
#pragma aux vertical_water_read_hit_timer value [eax] modify exact [eax];
long vertical_water_read_hit_timer(void)
{
    return WATER_SHORT(vertical_water_hit_timer);
}

long vertical_water_read_sector(void);
#pragma aux vertical_water_read_sector value [edx] modify exact [edx];
long vertical_water_read_sector(void)
{
    return WATER_SHORT(vertical_water_player_sector);
}

unsigned char *vertical_water_sector_base(void);
#pragma aux vertical_water_sector_base value [edx] modify exact [edx];
unsigned char *vertical_water_sector_base(void)
{
    return (unsigned char *)&vertical_water_player_sector;
}

unsigned char *vertical_water_z_base(void);
#pragma aux vertical_water_z_base value [ebx] modify exact [ebx];
unsigned char *vertical_water_z_base(void)
{
    return (unsigned char *)&vertical_water_player_z;
}

short *vertical_water_sector_pointer(unsigned char *base);
#pragma aux vertical_water_sector_pointer parm [edx] value [edx] modify exact [edx];
short *vertical_water_sector_pointer(unsigned char *base)
{
    return (short *)(base+vertical_water_ebp());
}

/* The coordinate offset in EAX is four times the valid player index. */
long *vertical_water_z_pointer(unsigned char *base,unsigned long offset);
#pragma aux vertical_water_z_pointer parm [ebx] [eax] value [ebx] modify exact [ebx];
long *vertical_water_z_pointer(unsigned char *base,unsigned long offset)
{
    return (long *)(base+offset);
}

/* A private CALL uses an ordinary return in place of the most recent
   push. The remaining real pushed operands and owner homes are formals. */
void vertical_water_save_sector(short *sector,volatile WaterSaveSuffix frame);
#pragma aux vertical_water_save_sector parm caller [edx] [] modify exact [];
void vertical_water_save_sector(short *sector,volatile WaterSaveSuffix frame)
{
    frame.owner.sector_pointer=sector;
}

unsigned char *vertical_water_y_base(void);
#pragma aux vertical_water_y_base value [edx] modify exact [edx];
unsigned char *vertical_water_y_base(void)
{
    return (unsigned char *)&vertical_water_player_y;
}

short *vertical_water_reload_sector(volatile WaterReadSuffix frame);
#pragma aux vertical_water_reload_sector parm caller [] value [ecx] modify exact [ecx];
short *vertical_water_reload_sector(volatile WaterReadSuffix frame)
{
    return frame.owner.sector_pointer;
}

long *vertical_water_y_pointer(unsigned char *base,unsigned long offset);
#pragma aux vertical_water_y_pointer parm [edx] [eax] value [edx] modify exact [edx];
long *vertical_water_y_pointer(unsigned char *base,unsigned long offset)
{
    return (long *)(base+offset);
}

long *vertical_water_x_pointer(unsigned long offset);
#pragma aux vertical_water_x_pointer parm [eax] value [eax] modify exact [eax];
long *vertical_water_x_pointer(unsigned long offset)
{
    return (long *)((unsigned char *)&vertical_water_player_x+offset);
}

short vertical_water_read_timer(void);
#pragma aux vertical_water_read_timer value [ax] modify exact [];
short vertical_water_read_timer(void)
{
    return WATER_SHORT(vertical_water_timer);
}

void vertical_water_store_timer(unsigned long timer_carrier);
#pragma aux vertical_water_store_timer parm [edx] modify exact [];
void vertical_water_store_timer(unsigned long timer_carrier)
{
    *(volatile unsigned short *)((volatile unsigned char *)&vertical_water_timer+vertical_water_ebp()) = (unsigned short)timer_carrier;
}

unsigned long vertical_water_timer_carry(unsigned long timer_carrier);
#pragma aux vertical_water_timer_carry parm [ebx] value [ecx] modify exact [ecx];
unsigned long vertical_water_timer_carry(unsigned long timer_carrier)
{
    return timer_carrier;
}
