/* Link-only storage for the startup tables. The demo's data ordering
 * and the final size of the sequence array are separate questions. */
#include "boardini.h"
#include "objseq.h"
#include "crush.h"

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

/* Link-only storage and external calls for the crusher and animation
 * modules. These capacities keep arrays separate in this trial. */
CrusherBank crush_banks[25];
CrusherSector sector[1024], *crush_current_sector;
CrusherWall wall[8192];
CrusherSprite sprite[4096];
#ifdef FATE_BOARD_UPDATES
short numsectors, headspritesect[1025], nextspritesect[4096], tilesizy[4096];
#else
short numsectors, headspritesect[1024], nextspritesect[4096], tilesizy[4096];
#endif
long dispatch_crush_silent, player_x[16], player_y[16], player_horizon[16];
#ifdef FATE_BOARD_UPDATES
short player_sector[16], first_player_sprite[16], sprite_actor_index[4096];
#else
short player_sector, first_player_sprite, sprite_actor_index[4096];
#endif
#ifndef FATE_BOARD_UPDATES
short held_sprite_type, holding_sprite;
#endif
unsigned char actor_kind[ACTOR_SLOTS], crush_view_kick;
long crush_view_before, crush_view_after;
#ifdef FATE_BOARD_UPDATES
short difficulty_divisor;
long status_right_tenths[16];
#else
short difficulty_divisor, status_left_tenths;
long status_right_tenths;
long prestep_value, prestep_speed, prestep_direction;
unsigned char prestep_hold;
#endif
long animatecnt, *animateptr[512], animategoal[512], animatevel[512], animateacc[512];
#ifndef FATE_BOARD_UPDATES
long numinterpolations, startofdynamicinterpolations;
#endif
long *curipos[1024], oldipos[1024], bakipos[1024];

char crush_invalid_sector_text[64], crush_invalid_bank_text[64];
char crush_init_invalid_text[64], crush_init_limit_text[64];
char dispatch_invalid_bank[64], dispatch_disabled_bank[64];
char lookup_invalid_bank[64], lookup_disabled_bank[64];
char crusher_index_error[64], crusher_inactive_error[64];
char crusher_sector_error[64], crusher_lookup_error[64];
char crusher_bad_sector[64], crusher_null_record[64];
char crusher_update_bad_bank[64], crusher_update_disabled[64], crusher_update_bad_sector[64];
char activate_bad_bank[64], activate_disabled[64], activate_bad_sector[64], activate_bad_slot[64];
char trigger_bad_bank[64], trigger_inactive_bank[64], trigger_bad_sector[64], trigger_bad_entry[64];
char invalid_crush_sprite[64], invalid_flatten_sector[64], null_crusher_sound[64];
char crushed_sprite_null_record[64], crushed_sprite_bad_sector[64], invalid_difficulty_message[64];

/* Keep separate symbols so cross-image provider checks can distinguish
 * callbacks. Watcom folds three empty bodies into the same return. */
static const char *volatile last_error;
static volatile int last_sample;
static volatile short last_slot;

void report_game_error(const char *message) { last_error = message; }
void play_sound(int sample, long x, long y, int repeat) { last_sample = sample; }
void start_sequence(short slot) { last_slot = slot; }

int main(void)
{
    initialize_board_actors();
    init_object_sequences();
    return actor_enabled[1] != 5 || object_sequence_definitions[73].start != 1437;
}
