/* The first distance check leaves the sprite byte offset in EDX for
   the second. Unsigned subtraction preserves wrapping before labs. */
typedef struct { unsigned long value; char rest[40]; } SpriteCoordinate;
extern SpriteCoordinate sprite_x[], sprite_y[];
extern unsigned long player_x, player_y;
extern long absolute_long(long);
#pragma aux absolute_long modify exact [eax];
/* Name the same runtime entry separately to prevent a shared call tail. */
extern long absolute_y(long);
#pragma aux absolute_y "absolute_long_" modify exact [eax];
extern long distance_result(long);
#pragma aux distance_result = parm [eax] value [eax] modify exact [];
extern int byte_offset(int);
#pragma aux byte_offset = parm [edx] value [edx] modify exact [];
#define POSITION(field, offset) (*(const unsigned long *)((const char *)(field) + (offset)))

#ifdef STACK_INDEX
#pragma aux action_distance_x "stack_distance_x_" parm caller [] modify exact [eax edx]
#else
#pragma aux action_distance_x parm [edi] modify exact [eax edx]
#endif
long action_distance_x(int index)
{
    int offset = byte_offset((short)index * (int)sizeof(SpriteCoordinate));
    return distance_result(absolute_long((long)(player_x - POSITION(sprite_x, offset))));
}
#ifndef STACK_INDEX
#pragma aux action_distance_y parm [edx] modify exact [eax]
long action_distance_y(int offset)
{
    return distance_result(absolute_y((long)(player_y - POSITION(sprite_y, offset))));
}
#endif
