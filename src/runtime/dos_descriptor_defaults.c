/* Initial descriptor mode table and its pointer. */
#pragma pack(push, 1)
typedef struct {
    unsigned long count;
    unsigned long modes[20];
    unsigned long *mode_table;
} DescriptorDefaults;
#pragma pack(pop)

#pragma data_seg("_DATA", "DATA")
DescriptorDefaults descriptor_defaults = {
    20, { 1, 2, 2, 3, 2 }, descriptor_defaults.modes
};
#pragma data_seg()
typedef char descriptor_defaults_size_check[sizeof(DescriptorDefaults) == 88 ? 1 : -1];
