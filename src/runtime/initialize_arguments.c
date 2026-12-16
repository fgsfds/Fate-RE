/* Allocate one block for the DOS command-line copy and its argument vector. */
extern char *command_line, *program_name;
extern char **argument_vector, **argv_pointer;
extern unsigned argument_count, argc_value;
extern unsigned parse_command_line(char *, char **, char **);
#pragma aux parse_command_line parm [eax] [edx] [ebx] value [eax] modify exact [eax ebx ecx edx esi edi];
extern void *allocate_arguments(unsigned);
#pragma aux allocate_arguments "malloc_" parm [eax] value [eax] modify exact [eax];
extern void *memcpy(void *, const void *, unsigned);
#pragma intrinsic(memcpy);
/* Preserve ES without changing the compiler's stack frame. */
extern unsigned short get_copy_segment(void);
#pragma aux get_copy_segment = "mov ax,es" value [ax] modify exact [ax];
extern void use_data_segment(void);
#pragma aux use_data_segment = "mov ax,ds" "mov es,ax" modify exact [ax];
extern void restore_copy_segment(unsigned short);
#pragma aux restore_copy_segment = "mov es,ax" parm [ax] modify exact [];

void initialize_arguments(void);
#pragma aux initialize_arguments modify exact [eax];
void initialize_arguments(void)
{
    char *end, *copy;
    char **vector;
    unsigned count, length, vector_bytes;

    count = parse_command_line(command_line, 0, &end) + 1;
    length = (unsigned)(end - command_line) + 1;
    vector_bytes = count * sizeof(char *);
    copy = (char *)allocate_arguments(vector_bytes + sizeof(char *) + length);
    if (copy) {
        vector = (char **)(copy + length);
        argument_vector = vector;
        {
            unsigned short segment = get_copy_segment();
            use_data_segment();
            memcpy(copy, command_line, length);
            restore_copy_segment(segment);
        }
        vector[0] = program_name;
        parse_command_line(copy, vector + 1, &end);
        *(char **)((char *)vector + vector_bytes) = 0;
        argument_count = count;
    } else {
        argument_vector = 0;
        argument_count = 0;
    }
    argc_value = count;
    argv_pointer = argument_vector;
}
