/* Refresh the heap limit from the data selector for the applicable extenders.
 * This fragment falls through in expand_dgroup's shared frame.
 */
extern volatile unsigned char dos_extender_type, extender_flags;
extern volatile unsigned long memory_limit;
extern unsigned char type_in_bl(unsigned char);
#pragma aux type_in_bl = parm [bl] value [bl] modify exact [];
extern unsigned long data_segment_limit(void);
#pragma aux data_segment_limit = "xor eax,eax" 0x8c 0xd8 "lsl eax,eax" value [eax] modify exact [eax];

void update_segment_limit(void);
#pragma aux update_segment_limit modify exact [eax ebx] aborts;
void update_segment_limit(void)
{
    unsigned char type = type_in_bl(dos_extender_type);
    if (type < 2 || type > 8 || extender_flags != 0) return;
    memory_limit = data_segment_limit() + 1;
}
