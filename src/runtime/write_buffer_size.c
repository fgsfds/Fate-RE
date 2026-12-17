/* Select the DOS text-write buffer size from available stack space. */
unsigned text_write_buffer_size(unsigned);
#pragma aux text_write_buffer_size parm [edx] value [edi] modify exact [edi];
unsigned text_write_buffer_size(unsigned available)
{
    unsigned size = 0x200;
    if (available < 0x230) size = 0x80;
    return size;
}
