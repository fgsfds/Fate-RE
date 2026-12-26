typedef struct { long x, y, z; } Position;
extern short tilesizy[];
extern char error_buffer[];
extern char float_sprite_overflow[];
extern int rand(void);
#pragma aux rand modify exact [eax];
extern void updatesector(long, long, short *);
#pragma aux updatesector modify exact [eax ebx edx];
extern short spawn_sprite_at_position(short, Position *, short);
#pragma aux spawn_sprite_at_position modify exact [eax ebx edx];
extern void report_game_error(const char *);
#pragma aux report_game_error modify exact [eax];
extern int format_game_error(char *, const char *, ...);
#pragma aux format_game_error "sprintf_" parm caller [] modify exact [eax edx];

void spawn_float_sprite(short type, short shift_x, short shift_y, const Position *origin, short velocity);
#pragma aux spawn_float_sprite parm routine [eax] [edx] [ebx] [ecx] modify exact [eax ebx ecx edx];
void spawn_float_sprite(short type, short shift_x, short shift_y, const Position *origin, short velocity)
{
    Position point;
    short where, slot;
    long count;
    point.x = origin->x + ((short)(rand() * 2) >> shift_x);
    point.y = origin->y + ((short)(rand() * 2) >> shift_y);
    updatesector(point.x, point.y, &where);
    if (where < 0)
        return;
    point.z = sector[where].floorz - 1000;
    slot = spawn_sprite_at_position(type, &point, where);
    sprite[slot].z = sector[where].floorz - (tilesizy[sprite[slot].picnum] * sprite[slot].yrepeat) * 2 - 1000;
    sprite[slot].zvel = velocity;
    count = ++float_sprite_count;
    if (count > 511) {
        format_game_error(error_buffer, float_sprite_overflow);
        report_game_error(error_buffer);
    }
    float_sprite_list[float_sprite_count] = slot;
}
