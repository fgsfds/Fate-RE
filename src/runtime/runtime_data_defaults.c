/* Initial runtime values. The packed layout follows the stored DOS data. */
#pragma pack(push, 1)
typedef struct {
    unsigned short control_word;
    unsigned short heap_hook;
    unsigned long heap_growth_enabled, minimum_heap_growth;
    unsigned long file_mode, random_seed;
    char path_variable[5], dpmi_vendor[16];
    unsigned short initial_stack_selector;
    char stack_overflow_message[18];
} RuntimeDefaults;
#pragma pack(pop)

#pragma data_seg("_DATA", "DATA")
RuntimeDefaults runtime_defaults = {
    0x127f, 0, 1, 16, 0x100, 1,
    "PATH", "RATIONAL DOS/4G", 0, "Stack Overflow!\r\n"
};
#pragma data_seg()
typedef char runtime_defaults_size_check[sizeof(RuntimeDefaults) == 61 ? 1 : -1];
