/* Select the DOS text-write buffer size from available stack space. */
unsigned text_write_buffer_size(unsigned);
#pragma aux text_write_buffer_size parm [edx] value [edi] modify exact [edi];
unsigned text_write_buffer_size(unsigned available)
{
    unsigned size = 0x200;
    if (available < 0x230) size = 0x80;
    return size;
}

unsigned align_write_buffer(unsigned);
#pragma aux align_write_buffer parm [edi] value [eax] modify exact [eax];
unsigned align_write_buffer(unsigned size) { return (size + 3) & ~3U; }

unsigned clear_write_count(void);
#pragma aux clear_write_count value [edx] modify exact [edx];
unsigned clear_write_count(void) { return 0; }

unsigned clear_write_cursor(void);
#pragma aux clear_write_cursor value [esi] modify exact [esi];
unsigned clear_write_cursor(void) { return 0; }
