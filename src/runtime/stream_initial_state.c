/* Initial runtime stream slots and workspace. */
#pragma pack(push, 1)
typedef struct {
    unsigned char reserved_prefix[12];
    unsigned long flags, descriptor;
    unsigned char reserved_suffix[6];
} StreamSlot;

typedef struct {
    unsigned char prefix[6];
    StreamSlot streams[5];
    unsigned char workspace[390];
    unsigned char marker;
} StreamInitialState;
#pragma pack(pop)

StreamInitialState runtime_stream_initial_state = {
    { 0 },
    {
        { { 0 }, 1, 0, { 0 } },
        { { 0 }, 2, 1, { 0 } },
        { { 0 }, 2, 2, { 0 } },
        { { 0 }, 3, 3, { 0 } },
        { { 0 }, 2, 4, { 0 } }
    },
    { 0 }, 'a'
};
