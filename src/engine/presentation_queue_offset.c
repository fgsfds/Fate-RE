/* Calculate the byte offset of a 36-byte presentation queue entry. */
extern unsigned presentation_queue_index(void);
#pragma aux presentation_queue_index = "" value [ebp] modify exact [];
unsigned presentation_queue_offset(void);
#pragma aux presentation_queue_offset value [eax] modify exact [eax];
unsigned presentation_queue_offset(void)
{
    unsigned index = presentation_queue_index();
    return (index + (index << 3)) << 2;
}
