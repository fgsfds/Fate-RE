typedef struct {
    unsigned long reserved[6];
    short sector;
} MovementSpriteHead;

short movement_read_sprite_sector(MovementSpriteHead *sprite);
#pragma aux movement_read_sprite_sector parm [esi] value [bx] modify exact [];
short movement_read_sprite_sector(MovementSpriteHead *sprite)
{
    return sprite->sector;
}
