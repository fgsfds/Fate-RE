/* Link-only storage for the startup tables. The demo's data ordering
 * and the final size of the sequence array are separate questions. */
#include "boardini.h"
#include "objseq.h"

ActorDestination startup_actor_destinations[ACTOR_SLOTS];
SavedActorPosition startup_saved_actor_positions[ACTOR_SLOTS];
ActorWaypoints startup_actor_waypoints[ACTOR_SLOTS];
ActorTiles startup_actor_tile_rows[ACTOR_SLOTS];
long actor_z_offset[ACTOR_SLOTS];
short actor_health[ACTOR_SLOTS], saved_actor_lotag[ACTOR_SLOTS];
signed char actor_enabled[ACTOR_SLOTS];
unsigned char actor_board[ACTOR_SLOTS], actor_mode[ACTOR_SLOTS];
unsigned char actor_profile[ACTOR_SLOTS], actor_sequence_initial[ACTOR_SLOTS];
unsigned char actor_projectile_type[ACTOR_SLOTS];
/* The initializer addresses rows 1 through 73. */
ObjectSequenceDefinition object_sequence_definitions[74];

int main(void)
{
    initialize_board_actors();
    init_object_sequences();
    return actor_enabled[1] != 5 || object_sequence_definitions[73].start != 1437;
}
