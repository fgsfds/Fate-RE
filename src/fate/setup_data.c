/* Timer, sound and video settings in their original declaration order. */
#include "viddefs.h"

#pragma data_seg("CONST", "DATA")
const char timer_init_error[] = "inittimer() : Failed to init timer system!";
const char timer_callback_error[] = "inittimer() : Failed to register game timer!";
const char remove_timer_error[] = "uninittimer() : Failed to remove game timer!";
const char shutdown_timer_error[] = "uninittimer() : Failed to uninit SOS timer system!";

const char audio_config_filename[] = "hmiset.cfg";
const char audio_config_open_error[] = "Could not open hmiset.cfg!";
const char digital_section[] = "DIGITAL";
const char device_id_key[] = "DeviceID";
const char device_port_key[] = "DevicePort";
const char device_dma_key[] = "DeviceDMA";
const char device_irq_key[] = "DeviceIRQ";

const char sound_index_memory_error[] = "setupdigi() : Couldn't malloc mem for digilist!";
const char sound_archive_filename[] = "sounds";
const char sound_archive_open_error[] = "setupdigi() : Couldn't open sounds file";
const char audio_system_init_error[] = "initsoundfx() : Failure on DIGI System init!";
const char audio_driver_init_error[] = "initsoundfx() : Failure on DIGI Driver init!";
const char audio_callback_error[] = "initsoundfx() : Could not register mix function!";
const char audio_configuration_error[] = "could not read sound config!";
const char sound_cache_error[] = "No K_Cache MEM for sounds!";

const char sample_callback_overflow[] = "sampledone() : Num sounds overflow!";
const char sound_slot_overflow[] = "maxsounds violated in stopsound()";
const char null_sample_handle[] = "tried to stop a NULL_HANDLE sound";
const char stop_sample_error[] = "Error on sosDIGIStopSample() call!";
const char sprite_sound_slot_overflow[] = "maxssprites violated in stopspritesound()";
const char stop_sprite_sample_error[] = "Error on sosDIGIStopSample() call!";
const char stopped_sprite_message[] = "stopped sprnum %d";
const char invalid_sound_number[] = "Bad SoundNum!";

const unsigned char hex_digits[] = "0123456789ABCDEF";
const char configuration_true[] = "YES";
const char configuration_true_output[] = "Yes";
const char configuration_false_output[] = "No";

const char video_option[] = "VIDMODE";
const char question_option[] = "?";
const char help_option[] = "HELP";
const char video_description[] = "configure video mode";
const char help_description[] = "help screen";

const char chain_mode[] = "CHAIN";
const char vesa_mode[] = "VESA";
const char buffered_mode[] = "SCREENBUFFER";
const char tseng_mode[] = "TSENG";
const char paradise_mode[] = "PARADISE";
const char s3_mode[] = "S3CHIPSET";

const char video_settings_filename[] = "video.dat";
const char demo_version[] = "0.90a";
const char demo_name[] = "FATE DEMO";
const char demo_title_format[] = "%s V%s\n";

#define SHADE "\xb1"
#define BORDER SHADE SHADE SHADE SHADE SHADE SHADE SHADE SHADE
const char video_resolution_header[] = " %-15s ";
const char video_resolution_blank[] = SHADE "               " SHADE;
const char video_resolution_row[] = SHADE "  %4d x %4d  " SHADE;
const char video_resolution_footer[] = BORDER BORDER SHADE;
const char video_settings_border[] = BORDER BORDER SHADE SHADE;
const char video_settings_mode_format[] = SHADE "  %-12s  " SHADE;
const char video_settings_separator[] = SHADE "                " SHADE;

const char video_newline[] = "\n";
const char video_mode_format[] = "Graphics mode: %s\n";
const char video_size_format[] = "   Resolution: %d x %d\n";
const char video_settings_instructions[] = "Loading...";
const char video_switch_hint[] = "\x1b TAB \x1a";
const char video_enter_hint[] = "Press ENTER to use the highlighted video";
const char video_escape_hint[] = "mode and resolution or ESC to use the default";
const char video_default_format[] = "of %s @ %dx%d";
const char video_arrow_hint[] = " Use the UP/DOWN arrow keys ";
const char video_mode_hint[] = "   to select a video mode   ";
const char video_resolution_hint[] = "to select a video resolution";

const char command_line_title[] = "FATE command line options:\n";
const char command_line_format[] = "     /%-16s %s\n";
const char map_extension[] = ".MAP";
const char extension_separator[] = ".";
#pragma data_seg()

const unsigned char *hex_digit_set = hex_digits;
unsigned long hex_place_values[] = {
    1UL, 1UL << 4, 1UL << 8, 1UL << 12,
    1UL << 16, 1UL << 20, 1UL << 24, 1UL << 28
};
long fade_level = 255;

const char *command_line_switches[] = {video_option, question_option, help_option};
const char *command_line_descriptions[] = {video_description, help_description, help_description};
const char *video_mode_names[] = {
    chain_mode, vesa_mode, buffered_mode, tseng_mode, paradise_mode, s3_mode
};

short chain_mode_widths[] = {320, 360, 400};
short chain_mode_heights[] = {200, 360, 400};
struct ResolutionIndices chain_resolution_indices[] = {{0, 0}, {1, 1}, {2, 2}};
short vesa_mode_widths[] = {320, 640};
short vesa_mode_heights[] = {200, 480};
struct ResolutionIndices vesa_resolution_indices[] = {{0, 0}, {1, 1}};

long text_mode = 2;
long text_width = 320;
long text_height = 200;
int selected_cd_track = 0;
short active_cd_track = 0;
static short cd_padding = 0;
