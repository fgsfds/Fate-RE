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
extern int choice(int, long, long);
#pragma aux choice = parm [eax] [esi] [ebx] value [eax] modify exact [];

extern int indexed_choice(int, long, long, int);
#pragma aux indexed_choice = parm [eax] [esi] [ebx] [edi] value [eax] modify exact [];
extern int index_offset(int);
#pragma aux index_offset = parm [eax] value [eax] modify exact [];
/* The shared choices read the index in DI or in the inherited stack
   slot at ESP+4. The two contexts must keep distinct calling conventions. */
#ifdef STACK_SOUND
#pragma aux indexed_sound parm caller [] modify exact [eax ebx ecx edx esi]
#define INDEX_RESULT(id, x, y, index) choice(id, x, y)
#else
#pragma aux indexed_sound parm [edi] modify exact [eax ebx ecx edx esi]
#define INDEX_RESULT(id, x, y, index) indexed_choice(id, x, y, index)
#endif
#define FROM_INDEX(name, base, count) \
int name(int index) { \
    int offset = index_offset((int)(short)index * (int)sizeof(SpriteCoordinate)); \
    long y = sound_y(*(long *)((char *)sprite_y + offset)); \
    long x = sound_x(*(long *)((char *)sprite_x + offset)); \
    return INDEX_RESULT(base + random_value() % count, x, y, index); \
}
#define FROM_OFFSET(name, base, count) \
int name(int offset) { \
    long y = sound_y(*(long *)((char *)sprite_y + offset)); \
    long x = sound_x(*(long *)((char *)sprite_x + offset)); \
    return choice(base + random_value() % count, x, y); \
}
#pragma aux offset_sound parm [edx] modify exact [eax ebx ecx edx esi]
#if defined(STACK_SOUND)
#pragma aux (indexed_sound) stack_sound_31
FROM_INDEX(stack_sound_31, 31, 5)
#pragma aux (indexed_sound) stack_sound_56
FROM_INDEX(stack_sound_56, 56, 2)
#pragma aux (indexed_sound) stack_sound_84
FROM_INDEX(stack_sound_84, 84, 3)
#pragma aux (indexed_sound) stack_sound_70
FROM_INDEX(stack_sound_70, 70, 3)
#elif defined(ALT_INDEX_SOUND)
/* One sight choice uses EDX for the scaled index instead of EAX. */
#pragma aux (indexed_sound) alternate_sound_56
int alternate_sound_56(int index)
{
    int sprite = (short)index;
    long y = sound_y(sprite_y[sprite].value);
    long x = sound_x(sprite_x[sprite].value);
    return indexed_choice(56 + random_value() % 2, x, y, index);
}
#elif defined(SIGHT_SOUND)
#pragma aux (indexed_sound) sight_sound_31
FROM_INDEX(sight_sound_31, 31, 5)
#pragma aux (indexed_sound) sight_sound_56
FROM_INDEX(sight_sound_56, 56, 2)
#pragma aux (indexed_sound) sight_sound_84
FROM_INDEX(sight_sound_84, 84, 3)
#pragma aux (indexed_sound) sight_sound_70
FROM_INDEX(sight_sound_70, 70, 3)
#else
#pragma aux (offset_sound) action_sound_56
FROM_OFFSET(action_sound_56, 56, 2)
#pragma aux (offset_sound) action_sound_84
FROM_OFFSET(action_sound_84, 84, 3)
#pragma aux (offset_sound) action_sound_70
FROM_OFFSET(action_sound_70, 70, 3)
#pragma aux (indexed_sound) second_action_sound
int second_action_sound(int index)
{
    int sprite = (short)index;
    long y = sound_y(sprite_y[sprite].value);
    long x = sound_x(sprite_x[sprite].value);
    return indexed_choice(31 + random_value() % 5, x, y, index);
}

#endif

#ifdef SIGHT_SOUND
extern void play_sound(long, long, long, long);
#pragma aux play_sound parm [eax] [edx] [ebx] [ecx] modify exact [eax edx]
/* The caller continues after playback. Keep Watcom from tail-calling. */
extern void after_sound(void);
#pragma aux after_sound = modify exact [];
#pragma aux emit_actor_sound parm [eax] [esi] [ebx] modify exact [eax ebx ecx edx esi]
void emit_actor_sound(int id, long x, long y)
{
    play_sound(id, sound_x(x), y, 4);
    after_sound();
}
#endif
