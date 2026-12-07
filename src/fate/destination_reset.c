extern volatile long board_init_input_read_index;
extern volatile long board_init_input_frame;
extern volatile long board_init_event_write_index;
extern volatile long board_init_received_write_index;
extern volatile long board_init_event_read_index;
extern volatile long board_init_numinterpolations;
extern volatile short board_init_teleport_count;
extern volatile short board_init_board_state_7dec4;
extern volatile short board_init_board_state_7dec2;
extern volatile short board_init_board_state_7dec6;
extern volatile short board_init_board_state_7debe;
extern volatile short board_init_rotating_sector_count;
extern volatile short board_init_board_state_7debc;
extern volatile short board_init_pan_sector_count;
extern volatile short board_init_board_state_1ba64[24];

void reset_destination_counters(long value);
#pragma aux reset_destination_counters parm [ecx] modify exact [];
void reset_destination_counters(long value)
{
    board_init_input_read_index = value;
    board_init_input_frame = value;
    board_init_event_write_index = value;
    board_init_received_write_index = value;
    board_init_event_read_index = value;
    board_init_numinterpolations = value;
}

void reset_destination_sector_counts(long table_offset, long value);
#pragma aux reset_destination_sector_counts parm [eax] [edx] modify exact [];
void reset_destination_sector_counts(long table_offset, long value)
{
    board_init_teleport_count = value;
    board_init_board_state_7dec4 = value;
    board_init_board_state_7dec2 = value;
    board_init_board_state_7dec6 = value;
    board_init_board_state_7debe = value;
    board_init_rotating_sector_count = value;
    board_init_board_state_7debc = value;
    board_init_pan_sector_count = value;
    *(volatile short *)((volatile unsigned char *)&board_init_board_state_1ba64 + table_offset) = value;
}
