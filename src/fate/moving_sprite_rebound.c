/* Private compiler context for the ordinary floor rebound at 0x13bef.
 * The selected instructions consume the caller's EBP record displacement,
 * floor Z at ESP+0x0c and height offset at ESP+0x1c. The synthetic stack
 * arguments put those same values at those offsets while testing the context.
 */
typedef unsigned long U32;

#pragma pack(push, 1)
typedef struct { short value; unsigned char rest[42]; } SpriteShort;
typedef struct { long value; unsigned char rest[40]; } SpriteLong;
#pragma pack(pop)

extern SpriteShort moving_sprite_zvel[4096];
extern SpriteLong moving_sprite_z[4096];

#define FIELD(array, bytes, type) (*(type *)((unsigned char *)&(array) + (bytes)))

extern short in_ax(short);
#pragma aux in_ax = "" parm [ax] value [ax] modify exact [];
extern long in_edx(long);
#pragma aux in_edx = "" parm [edx] value [edx] modify exact [];

extern long original_sprite_offset(void);
#pragma aux original_sprite_offset = "" value [ebp] modify exact [];

void floor_rebound_context(long, long, long, long, long, long, long);
#pragma aux floor_rebound_context parm caller [] modify exact [eax edx];

void floor_rebound_context(long ignored1, long ignored2, long floor_z,
                           long ignored4, long ignored5, long ignored6, volatile long height_offset)
{
    long sprite_offset = original_sprite_offset();
    short rebound = in_ax((short)(-(FIELD(moving_sprite_zvel, sprite_offset, short) >> 1)));
    long height = in_edx(height_offset);
    FIELD(moving_sprite_zvel, sprite_offset, short) = rebound;
    FIELD(moving_sprite_z, sprite_offset, long) = (long)((U32)floor_z - (U32)height);
}
