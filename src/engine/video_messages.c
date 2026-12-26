/* DPMI and VESA video error messages and Build renderer strings.
 * Maintain a separate allocation diagnostic for each case. The engine
 * uses a distinct address in each error path. */
#pragma data_seg("CONST", "DATA")
char video_dos_allocation_error[] = "DPMI_allocRealSeg failed!\n";
char map_video_allocate_error[] = "DPMI_allocSelector() failed!\n";
char map_video_linear_error[] = "DPMI_mapPhysicalToLinear() failed!\n";
char map_video_base_error[] = "DPMI_setSelectorBase() failed!\n";
char map_video_limit_error[] = "DPMI_setSelectorLimit() failed!\n";

char vesa_request_signature[] = "VBE2";
char vesa_reply_signature[] = "VESA";
char vesa_not_supported_message[] = "VESA not found!\n";
char vesa_mode_not_found_message[] = "VESA says that %ld*%ld is not currently supported.\n";

char engine_signature_failure[] = "Nice try.\n";
char tables_filename[] = "tables.dat";
char palette_filename[] = "palette.dat";
char engine_signature[] =
    "!!!! BUILD engine&tools programmed by Ken Silverman of E.G. RI.  "
    "(c) Copyright 1995 Ken Silverman.  Summary:  BUILD = Ken. !!!!";
char unsupported_chained_mode_message[] = "%ld * %ld chained mode not supported\n";
char out_of_memory_message[] = "OUT OF MEMORY\n";
#define SCREEN_ERROR "Not enough memory for screen allocation\n"
char screen_allocation_message_0[] = SCREEN_ERROR;
char screen_allocation_message_1[] = SCREEN_ERROR;
char screen_allocation_message_2[] = SCREEN_ERROR;
char screen_allocation_message_6[] = SCREEN_ERROR;
char screen_allocation_message_7[] = SCREEN_ERROR;
char tile_load_message[] = "Tile:%ld\n";
char frame_rate_format[] = "%d.%1d%1d frames per second\n";
#pragma data_seg()
