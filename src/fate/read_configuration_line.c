/* These register allocation hints emit no instructions. */
extern int keep_leading(int);
#pragma aux keep_leading = "" parm [ebx] value [ebx] modify exact [];
extern unsigned char *keep_current_pointer(unsigned char *);
#pragma aux keep_current_pointer = "" parm [eax] value [eax] modify exact [];
extern unsigned char *keep_old_cursor(unsigned char *);
#pragma aux keep_old_cursor = "" parm [esi] value [esi] modify exact [];
extern unsigned keep_output_index(unsigned);
#pragma aux keep_output_index = "" parm [ebx] value [ebx] modify exact [];

int read_configuration_line(Configuration *config, char *line, volatile unsigned capacity)
{
    unsigned char *cursor = config->section_insert;
    unsigned char *end;
    unsigned count;
    int result;
    int first;

    if (!cursor || (first = *cursor) == '[' || first == '\r')
        result = 0;
    else {
        end = config->buffer + config->length;
        count = 0;
        while (keep_leading(*cursor) == ' ')
            ++cursor;
        while ((int)*cursor != '\r' && count < capacity - 1) {
            unsigned char *former = keep_old_cursor(cursor);
            unsigned index = keep_output_index(count);
            unsigned char character;

            cursor = keep_current_pointer(cursor + 1);
            character = *former;
            ++count;
            line[index] = character;
        }

        cursor += 2;
        line[count] = '\0';
        if (cursor >= end)
            config->section_insert = 0;
        else
            config->section_insert = cursor;
        result = 1;
    }
    return result;
}
