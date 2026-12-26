/* Link-only stand-ins for the interrupt, DPMI, mixer and driver bridges.
   The trial links the complete audio C modules. It never calls these stubs. */
unsigned long detector_parameter_ax, detector_parameter_ch;
unsigned long detector_parameter_cl, detector_parameter_dx;
char dpmi_state_start[4], dpmi_state_end[4], mixer_state_start[4], mixer_state_end[4];

void allocate_dos_buffer(void) {}
void allocate_driver_memory(void) {}
void allocate_exchange_block(void) {}
void chain_original_timer(void) {}
void copy_driver_record(void) {}
void copy_far_driver_interface(void) {}
void driver_command_0(void) {}
void driver_command_11(void) {}
void driver_command_3(void) {}
void driver_command_5(void) {}
void driver_configure_secondary(void) {}
void driver_secondary_command_1(void) {}
void driver_secondary_command_2(void) {}
void driver_secondary_command_3(void) {}
void driver_secondary_command_4(void) {}
void free_dpmi_buffer(void) {}
void get_driver_alias(void) {}
void get_driver_tables(void) {}
void install_timer_vector(void) {}
void lock_memory_region(void) {}
void map_dpmi_buffer(void) {}
void query_dpmi_buffer(void) {}
void query_extender(void) {}
void read_driver_command_table(void) {}
void read_driver_image(void) {}
void read_driver_parameters(void) {}
void release_dos_buffer(void) {}
void release_driver_memory(void) {}
void release_exchange_block(void) {}
void restore_timer_vector(void) {}
void service_driver(void) {}
void set_driver_callback(void) {}
void unlock_memory_region(void) {}
void windows_driver_interrupt(void) {}
void windows_driver_interrupt_stop(void) {}

int main(void)
{
    return 0;
}
