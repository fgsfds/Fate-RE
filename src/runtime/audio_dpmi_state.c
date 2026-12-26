/* The resident driver bridge saves a copy of the selected driver record,
   its two far addresses, DPMI query results and a real-mode register block. */
char dpmi_state_start[4] = { 0 };
unsigned char copied_driver_record[80] = { 0 };
unsigned long driver_records = 0;
unsigned short driver_records_selector = 0;
static unsigned short records_reserved = 0;
unsigned long driver_callbacks = 0;
unsigned short driver_callbacks_selector = 0;
static unsigned short callbacks_reserved = 0;
unsigned long dpmi_memory_info = 0;
static unsigned long memory_details[11] = { 0 };
unsigned long real_mode_audio_registers[20] = { 0 };

/* The driver writes 16-bit values and the detector reads 32-bit slots. */
unsigned long detector_parameter_ax = 0;
unsigned long detector_parameter_cl = 0;
unsigned long detector_parameter_ch = 0;
unsigned long detector_parameter_dx = 0;
unsigned short driver_selector = 0;
char dpmi_state_end[4] = { 0 };
