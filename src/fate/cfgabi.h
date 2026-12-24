#ifndef FATE_CONFIG_ABI_H
#define FATE_CONFIG_ABI_H

typedef struct Configuration {
    unsigned flags;
    char filename[128];
    unsigned char *buffer;
    unsigned length;
    unsigned capacity;
    unsigned char *section_values;
    unsigned section_offset;
    unsigned char *section_start;
    unsigned char *key_start;
    unsigned char *value_start;
    unsigned char *key_cursor;
    unsigned char *section_insert;
} Configuration;
typedef char ConfigurationAbiSize[sizeof(Configuration) == 0xac ? 1 : -1];

/* This module passes arguments on the stack and uses EBX as scratch. */
#pragma aux config_call parm caller [] modify exact [eax ebx ecx edx];

int open_configuration(Configuration *config, const char *filename);
int close_configuration(Configuration *config);
int find_configuration_section(Configuration *config, const char *name);
int find_configuration_key(Configuration *config, const char *key);
int parse_configuration_integer(Configuration *config, int *value);
int copy_configuration_value(Configuration *config, char *output, unsigned size);
int read_configuration_line(Configuration *config, char *line, unsigned capacity);
int replace_configuration_value(Configuration *config, long value);
int write_configuration_value(Configuration *config, const char *value);
int read_configuration_boolean(Configuration *configuration, const char *key);
int read_configuration_integer(Configuration *configuration, const char *key, int *value);
int read_configuration_string(Configuration *configuration, const char *key, char *value, unsigned capacity);
int write_configuration_boolean(Configuration *config, const char *key, int value);
int remove_configuration_key(Configuration *config, const char *key);
int remove_configuration_section(Configuration *config, const char *name);
int append_configuration_section(Configuration *config, const char *name);
int append_configuration_value(Configuration *config, const char *key, const char *value, int width);
int append_configuration_integer(Configuration *config, const char *key, long value, int width, int radix);

#pragma aux (config_call) open_configuration;
#pragma aux (config_call) close_configuration;
#pragma aux (config_call) find_configuration_section;
#pragma aux (config_call) find_configuration_key;
#pragma aux (config_call) parse_configuration_integer;
#pragma aux (config_call) copy_configuration_value;
#pragma aux (config_call) read_configuration_line;
#pragma aux (config_call) replace_configuration_value;
#pragma aux (config_call) write_configuration_value;
#pragma aux (config_call) read_configuration_boolean;
#pragma aux (config_call) read_configuration_integer;
#pragma aux (config_call) read_configuration_string;
#pragma aux (config_call) write_configuration_boolean;
#pragma aux (config_call) remove_configuration_key;
#pragma aux (config_call) remove_configuration_section;
#pragma aux (config_call) append_configuration_section;
#pragma aux (config_call) append_configuration_value;
#pragma aux (config_call) append_configuration_integer;

#endif
