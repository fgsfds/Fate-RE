/* Link-only storage and callbacks for the front-end trial. Never execute
 * this image. The palette test supplies main and the shared palette data.
 * These array capacities apply only to this link. */
#include "palhost.c"
#include "sndslot.h"
#include "bsprite.h"

long numinterpolations, startofdynamicinterpolations, smoothratio;
long *curipos[1024], oldipos[1024], bakipos[1024];
short tilesizx[4096], tilesizy[4096], radarang[1280];
unsigned short sqrtable[4096];
spritetype sprite[4096];

long dispatch_mode, dispatch_active, presentation_width, presentation_height;
long text_mode, text_width, text_height, video_settings_record[3], video_setup_pending;
char video_settings_filename[80];
unsigned long hex_place_values[8];
const unsigned char *hex_digit_set;
char configuration_true[16], configuration_true_output[16], configuration_false_output[16];

int timer_callback_handle;
short timer_error;
char timer_init_error[80], timer_callback_error[80], remove_timer_error[80], shutdown_timer_error[80];
char audio_config_filename[80], audio_config_open_error[80], digital_section[32];
char device_id_key[32], device_port_key[32], device_dma_key[32], device_irq_key[32];
char audio_system_init_error[80], audio_driver_init_error[80], audio_callback_error[80];
char audio_configuration_error[80], error_buffer[256];
int audio_device_id, audio_device_port, audio_device_dma, audio_device_irq;
volatile unsigned char audio_enabled;
int audio_driver, audio_driver_buffer_size, audio_sample_rate, audio_driver_configuration[64];
void (*audio_timer_callback)(void);
volatile int audio_timer_handle;
unsigned long audio_flag_a, audio_flag_b, audio_pan_table[36];
long audio_level_a, audio_level_b, audio_last_tick, audio_tick;
short audio_listener_angles[16], audio_listener_index;
long audio_listener_x[16], audio_listener_y[16];

int sound_archive_handle;
long sample_bytes_read;
volatile int cache_scan_index, playback_slot;
void *sound_index_buffer;
SoundIndexEntry sound_index_storage[164], *sound_index_entries[164];
SoundSlot sound_slot_storage[16], *sound_slots[16];
SoundPlaybackCache sound_playback[16];
PlaybackDescriptor playback_descriptors[16];
unsigned char sound_cache[16][60000];
char sound_archive_filename[80], sound_archive_open_error[80], sound_index_memory_error[80];
char sample_callback_overflow[80], invalid_sound_number[80], null_sample_handle[80];
char sound_cache_error[80], sound_slot_overflow[80], sprite_sound_slot_overflow[80];
char stop_sample_error[80], stop_sprite_sample_error[80], stopped_sprite_message[80];

/* Keep distinct targets for the unresolved entry points. */
void apply_video_mode(void) {}
void clearview(void) {}
void dispatch_command(void) {}
void game_loop(void) {}
void nextpage(void) {}
void report_game_error(void) {}
void rotatesprite(void) {}
void timer_initialize(void) {}
void timer_register_callback(void) {}
void timer_remove_callback(void) {}
void timer_shutdown(void) {}
void audio_driver_init(void) {}
void audio_driver_shutdown(void) {}
void audio_set_pan(void) {}
void audio_set_volume(void) {}
void audio_system_init(void) {}
void audio_system_shutdown(void) {}
void queue_audio_sample(void) {}
void request_sample_stop(void) {}
