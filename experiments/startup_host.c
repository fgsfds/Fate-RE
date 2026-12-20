/* Storage for a link-only actor startup test. There is no game loop here. */
enum { ACTOR_SLOTS = 501 };

/* Two independent translation units own the record arrays and the
 * scalar arrays. Each consumes only the other unit's data. */
#ifdef RECORDS

typedef struct {
    long x, y, parameter_one, parameter_two;
} ActorDestination;

typedef struct {
    long x, y, z;
} SavedActorPosition;

typedef struct {
    short first, next;
} ActorWaypoints;

typedef struct {
    short base, mode_one, mode_two, mode_three, mode_four;
    short mode_five, mode_six, reserved_seven, reserved_eight;
} ActorTiles;

ActorDestination startup_actor_destinations[ACTOR_SLOTS];
SavedActorPosition startup_saved_actor_positions[ACTOR_SLOTS];
ActorWaypoints startup_actor_waypoints[ACTOR_SLOTS];
long actor_z_offset[ACTOR_SLOTS];
ActorTiles startup_actor_tile_rows[ACTOR_SLOTS];
extern short actor_health[ACTOR_SLOTS], saved_actor_lotag[ACTOR_SLOTS];
extern signed char actor_enabled[ACTOR_SLOTS];
extern unsigned char actor_profile[ACTOR_SLOTS], actor_board[ACTOR_SLOTS];

int check_first_actor(void)
{
    return actor_enabled[0] == -1 && actor_profile[1] == 1 &&
           actor_board[1] == 1 && actor_health[1] == 1000 &&
           saved_actor_lotag[1] == 0x2e65;
}
#else
short actor_health[ACTOR_SLOTS], saved_actor_lotag[ACTOR_SLOTS];
unsigned char actor_sequence_initial[ACTOR_SLOTS];
unsigned char actor_profile[ACTOR_SLOTS], actor_board[ACTOR_SLOTS];
signed char actor_enabled[ACTOR_SLOTS];
unsigned char actor_projectile_type[ACTOR_SLOTS], actor_mode[ACTOR_SLOTS];

extern long actor_z_offset[ACTOR_SLOTS];
extern void initialize_board_actors(void);
extern int check_first_actor(void);

int main(void)
{
    initialize_board_actors();
    return actor_z_offset[1] != 0 || !check_first_actor();
}
#endif
