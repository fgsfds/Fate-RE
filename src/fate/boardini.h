#ifndef FATE_BOARDINI_H
#define FATE_BOARDINI_H

enum { ACTOR_SLOTS = 501, ACTOR_DISABLED = -1 };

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

typedef char actor_destination_stride[(sizeof(ActorDestination) == 16) ? 1 : -1];
typedef char saved_actor_position_stride[(sizeof(SavedActorPosition) == 12) ? 1 : -1];
typedef char startup_actor_waypoints_stride[(sizeof(ActorWaypoints) == 4) ? 1 : -1];
typedef char startup_actor_tile_rows_stride[(sizeof(ActorTiles) == 18) ? 1 : -1];

extern ActorDestination startup_actor_destinations[ACTOR_SLOTS];
extern SavedActorPosition startup_saved_actor_positions[ACTOR_SLOTS];
extern ActorWaypoints startup_actor_waypoints[ACTOR_SLOTS];
extern ActorTiles startup_actor_tile_rows[ACTOR_SLOTS];
extern long actor_z_offset[ACTOR_SLOTS];
extern short actor_health[ACTOR_SLOTS], saved_actor_lotag[ACTOR_SLOTS];
extern signed char actor_enabled[ACTOR_SLOTS];
extern unsigned char actor_board[ACTOR_SLOTS], actor_mode[ACTOR_SLOTS];
extern unsigned char actor_profile[ACTOR_SLOTS], actor_sequence_initial[ACTOR_SLOTS];
extern unsigned char actor_projectile_type[ACTOR_SLOTS];

void initialize_board_actors(void);

#endif
