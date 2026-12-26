#ifndef RUNTIME_DOSMODE_H
#define RUNTIME_DOSMODE_H

typedef union {
    unsigned long value;
    unsigned char bytes[4];
} DescriptorMode;

#pragma pack(push, 1)
typedef struct {
    unsigned long count;
    DescriptorMode modes[20];
    DescriptorMode *mode_table;
} DescriptorDefaults;
#pragma pack(pop)
typedef char descriptor_defaults_size_check[sizeof(DescriptorDefaults) == 88 ? 1 : -1];
extern DescriptorDefaults descriptor_defaults;

#endif
