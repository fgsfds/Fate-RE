/* The ten diagnostics between the force constants and level transitions.
 * Each message occupies whole dwords including its terminator. */
#define MESSAGE(name, text) char name[(sizeof(text) + 3) & ~3U] = text

MESSAGE(sprite_event_overflow_text, " FALLTRIG: MAXFALLTRIG EXCEEDED! ");
MESSAGE(record_icon_error, " GET_ICON: CANT FIND ICON_PIC IN LOOKUP TABLE.");
MESSAGE(record_type_error, " GET_TYPE: CANT FIND SPRTYPE IN LOOKUP TABLE.");
MESSAGE(pan_overflow, " SETFLPAN.C: MAX_FLR_PAN EXCEEDED! ");
MESSAGE(start_sequence_overflow_text, " STARTSEQ: MAX_SEQ_LIST EXCEEDED! ");
MESSAGE(player_projectile_overflow, " PMSLFIR: MAX_MSL_LIST EXCEEDED! ");
MESSAGE(actor_projectile_overflow, " MSLFIR: MAX_MSL_LIST EXCEEDED! ");
MESSAGE(listed_sprite_overflow_text, " SPRMVLST: MAX_SPRUD_LIST EXCEEDED! ");
MESSAGE(float_sprite_overflow, " FLOATUP: MAX_FLT_LIST EXCEEDED! ");
MESSAGE(terminal_table_error, "\n TELEPORT(): TERM Not Found");

#undef MESSAGE
