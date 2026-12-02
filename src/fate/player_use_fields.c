/* Actual adjacent DOS data tables behind the owner's wall field access.
   Build Engine & Tools copyright (c) 1993-1997 Ken Silverman.
   See BUILDLIC.TXT. */
#pragma pack(push,1)
typedef struct {
    long x,y;
    short point2,nextwall,nextsector,cstat,picnum,overpicnum;
    signed char shade;
    unsigned char pal,xrepeat,yrepeat,xpanning,ypanning;
    short lotag,hitag,extra;
} UseFieldsWall;
#pragma pack(pop)

typedef struct {
    short sine[2048];
    UseFieldsWall walls[8192];
} UseFieldsWorld;

typedef struct {
    long positioned_x;
    long geometry_player;
    long sprite_player;
    unsigned long prior_offset_or_pointer;
    long event_or_sprite_tile;
    unsigned long input_home;
} UseFieldsFrame;

typedef char use_wall_size[sizeof(UseFieldsWall)==32 ? 1 : -1];
typedef char use_world_size[sizeof(UseFieldsWorld)==0x41000UL ? 1 : -1];
typedef char use_frame_size[sizeof(UseFieldsFrame)==24 ? 1 : -1];

/* The linker binds the whole genuine table region at the sine base. */
extern volatile UseFieldsWorld use_fields_world;
extern volatile short use_fields_held_wall[16];

enum { WALL_PICNUM = 16, WALL_OVERPICNUM = 18, WALL_LOTAG = 26 };

/* The owner supplies 32 times a valid wall index, or the unsigned dword
   representation of -32 for its query sentinel. Finish unsigned integer
   arithmetic before forming a pointer in the complete two-table object.
   The sentinel selects a real sine short of index 2040, 2041, or 2045.
   Every other permitted offset selects the named short in a wall record. */
#define WALL_WORD_ADDRESS(offset,field) \
    ((volatile unsigned char *)&use_fields_world + \
        ((offset) + sizeof(use_fields_world.sine) + (field)))
#define WALL_SIGNED_WORD(offset,field) (*(volatile short *)WALL_WORD_ADDRESS(offset,field))
#define WALL_UNSIGNED_WORD(offset,field) (*(volatile unsigned short *)WALL_WORD_ADDRESS(offset,field))

long use_fields_previous_lotag(unsigned long wall_offset);
#pragma aux use_fields_previous_lotag parm [eax] value [eax] modify exact [eax];
long use_fields_previous_lotag(unsigned long wall_offset)
{
    return WALL_SIGNED_WORD(wall_offset,WALL_LOTAG);
}

unsigned long use_fields_input(volatile UseFieldsFrame frame);
#pragma aux use_fields_input parm caller [] value [eax] modify exact [eax];
unsigned long use_fields_input(volatile UseFieldsFrame frame)
{
    return frame.input_home;
}

long use_fields_masked_input(unsigned long carrier);
#pragma aux use_fields_masked_input parm [eax] value [eax] modify exact [eax];
long use_fields_masked_input(unsigned long carrier)
{
    return (short)carrier;
}

/* The low signed player word is a valid slot in 0 through 15. */
long use_fields_release_held(unsigned long raw_player);
#pragma aux use_fields_release_held parm [esi] value [eax] modify exact [eax];
long use_fields_release_held(unsigned long raw_player)
{
    long player=(short)raw_player;
    use_fields_held_wall[player]=-1;
    return player;
}

long use_fields_query_lotag(unsigned long wall_offset);
#pragma aux use_fields_query_lotag parm [eax] value [edx] modify exact [edx];
long use_fields_query_lotag(unsigned long wall_offset)
{
    return WALL_SIGNED_WORD(wall_offset,WALL_LOTAG);
}

long use_fields_query_overpic(unsigned long wall_offset);
#pragma aux use_fields_query_overpic parm [eax] value [edx] modify exact [edx];
long use_fields_query_overpic(unsigned long wall_offset)
{
    return WALL_SIGNED_WORD(wall_offset,WALL_OVERPICNUM);
}

/* On each store, EAX carries the query result sampled after sound. */
void use_fields_set_overpic(unsigned long wall_offset,unsigned long tile);
#pragma aux use_fields_set_overpic parm [eax] [ecx] modify exact [];
void use_fields_set_overpic(unsigned long wall_offset,unsigned long tile)
{
    WALL_UNSIGNED_WORD(wall_offset,WALL_OVERPICNUM)=(unsigned short)tile;
}

long use_fields_query_pic(unsigned long wall_offset);
#pragma aux use_fields_query_pic parm [eax] value [eax] modify exact [eax];
long use_fields_query_pic(unsigned long wall_offset)
{
    return WALL_SIGNED_WORD(wall_offset,WALL_PICNUM);
}

void use_fields_set_pic(unsigned long wall_offset,unsigned long tile);
#pragma aux use_fields_set_pic parm [eax] [ebx] modify exact [];
void use_fields_set_pic(unsigned long wall_offset,unsigned long tile)
{
    WALL_UNSIGNED_WORD(wall_offset,WALL_PICNUM)=(unsigned short)tile;
}

unsigned long use_fields_heal_word_offset(unsigned long player);
#pragma aux use_fields_heal_word_offset parm [edi] value [eax] modify exact [eax];
unsigned long use_fields_heal_word_offset(unsigned long player)
{
    return player*2;
}

/* The timer loop carries the whole input dword even though the final
   timer write uses only the low word of the computed result. */
unsigned long use_fields_heal_timer_carrier(unsigned long carrier);
#pragma aux use_fields_heal_timer_carrier parm [ebx] value [ecx] modify exact [ecx];
unsigned long use_fields_heal_timer_carrier(unsigned long carrier)
{
    return carrier;
}

unsigned long use_fields_heal_player_offset(unsigned long player);
#pragma aux use_fields_heal_player_offset parm [edi] value [edx] modify exact [edx];
unsigned long use_fields_heal_player_offset(unsigned long player)
{
    return player;
}

long use_fields_heal_status_player(long player);
#pragma aux use_fields_heal_status_player parm [edi] value [eax] modify exact [eax];
long use_fields_heal_status_player(long player)
{
    return player;
}
