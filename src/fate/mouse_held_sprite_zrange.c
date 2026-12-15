/* Isolated source for the exact sprite Z-range argument load sequence. */
typedef unsigned long Dword;
typedef union { Dword value; unsigned short low_word; } Coordinate;
typedef struct {
    Coordinate x, y;
    Dword z;
    unsigned short cstat;
    short tile;
    unsigned char unused_10[5], yrepeat, unused_16[2];
    short sector;
    unsigned char unused_1a[6];
    unsigned short xvel, yvel;
    short zvel;
    unsigned char unused_26[6];
} Sprite;
typedef char check_sprite_size[sizeof(Sprite) == 44 ? 1 : -1];

extern Sprite sprite[4096];
extern void get_z_range(long x, long y, long z, short sector);
#pragma aux get_z_range parm routine [eax] [edx] [ebx] [ecx] \
    modify exact [eax ebx ecx edx];

/* The volatile tail keeps Watcom's otherwise eligible tail-call conversion
 * from replacing the target CALL. Only the compiler-verified 30-byte slice is
 * placed; this helper's setup and tail are not linked into the game. */
void held_sprite_zrange_index(long index);
#pragma aux held_sprite_zrange_index parm [eax] modify exact [eax ebx ecx edx];
void held_sprite_zrange_index(long index)
{
    volatile long post_call;
    get_z_range(sprite[index].x.value, sprite[index].y.value,
                sprite[index].z, sprite[index].sector);
    post_call = index;
}
