/* These hints preserve the original register assignments without emitting code. */
extern unsigned char keep_key_character(unsigned char);
#pragma aux keep_key_character = "" parm [ah] value [ah] modify exact [];
extern unsigned char keep_value_character(unsigned char);
#pragma aux keep_value_character = "" parm [dl] value [dl] modify exact [];
extern unsigned char keep_written_flag(unsigned char);
#pragma aux keep_written_flag = "" parm [dh] value [dh] modify exact [];
extern int keep_successful_result(int);
#pragma aux keep_successful_result = "" parm [eax] value [eax] modify exact [];
extern unsigned char *keep_next(unsigned char *);
#pragma aux keep_next = "" parm [edi] value [edi] modify exact [];

extern const char *keep_value_for_length(const char *);
#pragma aux keep_value_for_length = "" parm [eax] value [eax] modify exact [];
extern unsigned keep_required_with_value(unsigned, const char *);
#pragma aux keep_required_with_value = "" parm [ebx] [eax] value [ebx] modify exact [];
extern void postpone_end_config_load(void);
#pragma aux postpone_end_config_load = "" modify exact [ebx];
extern const char *keep_value_input(const char *);
#pragma aux keep_value_input = "" parm [esi] value [esi] modify exact [];
extern Configuration *keep_config_on_success(Configuration *);
#pragma aux keep_config_on_success = "" parm [ebx] value [ebx] modify exact [];
extern unsigned keep_config_length(unsigned);
#pragma aux keep_config_length = "" parm [ecx] value [ecx] modify exact [];
extern unsigned keep_config_count(unsigned);
#pragma aux keep_config_count = "" parm [edx] value [edx] modify exact [];
extern unsigned keep_config_tail(unsigned);
#pragma aux keep_config_tail = "" parm [ebx] value [ebx] modify exact [];
extern void defer_append_success(void);
#pragma aux defer_append_success = "" modify exact [eax];
int append_configuration_value(Configuration *config, const char *key, const char *value, int width)
{
    Configuration *owner;
    Configuration *copy_config;
    const char *number;
    volatile unsigned stored;
    unsigned required;
    unsigned length;
    int result;
    unsigned char *insert;
    unsigned char *next;
    unsigned char flags;

    value = keep_value_input(value);
    if (find_configuration_key(config, key)) {
        write_configuration_value(keep_config_on_success(config), value);
        return 1;
    }

    owner = config;
    number = keep_value_for_length(value);
    required = keep_required_with_value(width + 4, number);
    insert = owner->section_values;
    required += strlen(number);
    length = config->length;
    stored = required;
    length = length + required;
    copy_config = keep_config_on_success(config);
    if (length > copy_config->capacity)
        return 0;
    {
        unsigned beginning, tail, displacement;
        unsigned char *source;

        beginning = ((unsigned)copy_config->buffer);
        tail = keep_config_count(copy_config->length);
        tail = keep_config_tail(beginning + tail);
        displacement = stored;
        source = insert;
        tail -= (unsigned)insert;
        configuration_memmove(insert + displacement, source, tail);
    }
    for (;;) {
        unsigned char character = keep_key_character(*key);
        if (!character)
            break;
        ++key;
        --width;
        *insert = character;
        ++insert;
    }
    for (;;) {
        --width;
        if (width == -1) {
            next = keep_next(insert + 1);
            break;
        }
        *insert = ' ';
        insert = keep_next(insert + 1);
    }

    *insert = '=';
    insert = next + 1;
    *next = ' ';
    for (;;) {
        unsigned char character = keep_value_character(*value);
        next = keep_next(insert + 1);
        if (!character)
            break;
        ++value;
        *insert = character;
        insert = next;
    }

    *insert = '\r';
    postpone_end_config_load();
    config = keep_config_on_success(config);
    *next = '\n';
    required = stored;
    length = keep_config_length(config->length);
    flags = keep_written_flag(((unsigned char *)&config->flags)[1]);
    length = keep_config_length(length + required);
    flags = keep_written_flag(flags | 0x80);
    config->length = length;
    defer_append_success();
    result = keep_successful_result(1);
    ((unsigned char *)&config->flags)[1] = flags;
    return result;
}
