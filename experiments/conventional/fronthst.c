/* Link-only storage and callbacks for the front-end trial. Never execute
 * this image. The palette test supplies main and the shared palette data.
 * These array capacities apply only to this link. */
#define FATE_FRONTEND
#include "palhost.c"
#include "sndslot.h"
#include "bsprite.h"

long numinterpolations, startofdynamicinterpolations, smoothratio;
long *curipos[1024], oldipos[1024], bakipos[1024];
short tilesizx[4096], tilesizy[4096], radarang[1280];
unsigned short sqrtable[4096];
spritetype sprite[4096];

long dispatch_mode, dispatch_active, presentation_width, presentation_height;
long video_settings_record[3], video_setup_pending;

int timer_callback_handle;
short timer_error;
char error_buffer[256];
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

short resolution_count, selected_resolution;
unsigned short dos_segment, dos_buffer_offset;
short cd_drive_letter, cd_probe_result, cd_device_handle, cd_playback_pending;
unsigned short cd_buffers_segment, cd_buffer_offset, cd_request_segment, cd_driver_offset;
unsigned short cd_header_segment, cd_header_offset;
unsigned char cd_registers[50], cd_request_address[6], cd_header_address[6];
unsigned char cd_lead_out[4], cd_track_start[256][5];
short first_cd_track, last_cd_track;
char cd_driver_name[9];
short sintable[2048];
long window_left, window_top, window_right, window_bottom;

/* Keep distinct targets for the unresolved entry points. */
void restore_engine_video_mode(void) {}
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
