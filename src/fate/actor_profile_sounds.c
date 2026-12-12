/* Sound choice shared by sight and action paths in multiple actor profiles.
   The enclosing code joins the choices with ID in EAX and position in ESI:EBX. */
typedef struct { long value; char rest[40]; } SpriteCoordinate;
extern SpriteCoordinate sprite_x[], sprite_y[];
extern int random_value(void);
#pragma aux random_value modify exact [eax]

/* Zero-byte bindings describe the live registers at each join. */
extern long sound_y(long);
#pragma aux sound_y = parm [ebx] value [ebx] modify exact [ebx];
extern long sound_x(long);
#pragma aux sound_x = parm [esi] value [esi] modify exact [esi];
extern int in_edx(int);
#pragma aux in_edx = parm [edx] value [edx] modify exact [];
extern int index_offset(int);
#pragma aux index_offset = parm [eax] value [eax] modify exact [];
extern void play_sound(long, long, long, long);
#pragma aux play_sound parm [eax] [edx] [ebx] [ecx] modify exact [eax edx]

/* Only the switch through playback is placed. The private reset keeps
 * the default path joined with the other cases and DI live when needed.
 * Sight cases reload the index. Action cases after the first inherit EDX. */
#if defined(STACK_SOUND) || defined(STACK_ACTION)
#define STACK_INDEX
#else
extern void keep_index(int);
#pragma aux keep_index = parm [edi] modify exact [];
#endif
#ifdef STACK_SOUND
#define INDEX_TYPE volatile int
#else
#define INDEX_TYPE int
#endif
#if defined(STACK_SOUND)
#pragma aux dispatch_sound "stack_sight_dispatch_" parm [eax] [edx] [] modify exact [eax ebx ecx edx esi]
#elif defined(ALT_INDEX_SOUND)
#pragma aux dispatch_sound "alt_sight_dispatch_" parm [eax] [edx] [edi] modify exact [eax ebx ecx edx esi]
#elif defined(SIGHT_SOUND)
#pragma aux dispatch_sound "sight_dispatch_" parm [eax] [edx] [edi] modify exact [eax ebx ecx edx esi]
#elif defined(STACK_ACTION)
#pragma aux dispatch_sound "stack_dispatch_" parm [eax] [edx] [] modify exact [eax ebx ecx edx esi]
#elif defined(OFFSET_EDX)
#pragma aux dispatch_sound "alternate_dispatch_" parm [eax] [edx] [edi] modify exact [eax ebx ecx edx esi]
#else
#pragma aux dispatch_sound "action_dispatch_" parm [eax] [edx] [edi] modify exact [eax ebx ecx edx esi]
#endif
#if defined(STACK_SOUND) || defined(ALT_INDEX_SOUND) || defined(SIGHT_SOUND)
#define SIGHT
#endif
#define SPRITE_OFFSET(i) ((int)(short)(i) * (int)sizeof(SpriteCoordinate))
#define COORD(field) (*(long *)((char *)(field) + offset))
extern unsigned char actor_has_fired[];
void dispatch_sound(unsigned short tile, int offset, INDEX_TYPE index, int actor)
{
    int id;
    long x, y;
    switch (tile) {
    case 0x8f8:
    case 0x966:
#ifdef OFFSET_EDX
        offset = SPRITE_OFFSET(index);
#else
        offset = index_offset(SPRITE_OFFSET(index));
#endif
        y = sound_y(COORD(sprite_y));
        x = sound_x(COORD(sprite_x));
        id = 31 + random_value() % 5;
        break;
    case 0x9b8:
#ifdef ALT_INDEX_SOUND
        offset = in_edx(SPRITE_OFFSET(index));
#elif defined(SIGHT)
        offset = index_offset(SPRITE_OFFSET(index));
#endif
        y = sound_y(COORD(sprite_y));
        x = sound_x(COORD(sprite_x));
        id = 56 + random_value() % 2;
        break;
    case 0xa02:
#ifdef SIGHT
        offset = index_offset(SPRITE_OFFSET(index));
#endif
        y = sound_y(COORD(sprite_y));
        x = sound_x(COORD(sprite_x));
        id = 84 + random_value() % 3;
        break;
    case 0xa70:
#ifdef SIGHT
        offset = index_offset(SPRITE_OFFSET(index));
#endif
        y = sound_y(COORD(sprite_y));
        x = sound_x(COORD(sprite_x));
        id = 70 + random_value() % 3;
        break;
    default:
        goto done;
    }
    play_sound(id, sound_x(x), y, 4);
done:
    actor_has_fired[(short)actor] = 0;
#ifndef STACK_INDEX
    keep_index(index);
#endif
}
