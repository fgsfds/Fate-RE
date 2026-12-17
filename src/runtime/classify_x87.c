/* State and tag-mask model for the x87 classification routine. The probe
   accepts a pointer to the selected mask record. Only verified native
   instruction slices are placed into the historical routine. */
typedef unsigned short U16;
typedef unsigned long U32;
#pragma pack(push, 1)
typedef struct { U32 low, high; U16 exponent; } Extended;
typedef struct { U32 unused; U16 status, padding, tags; } State;
#pragma pack(pop)
void classify(Extended *value, State *state, const U16 *masks);
#pragma aux classify parm [ebx] [esi] [edi];
void classify(Extended *value, State *state, const U16 *masks)
{
    U16 exponent, condition, tags;
    tags = state->tags;
    if ((tags & masks[3]) == masks[3]) {
        condition = 0x41;
    } else {
        tags &= ~masks[3];
        exponent = value->exponent & 0x7fff;
        if (!exponent) {
            if (value->low | value->high)
                condition = 0x44;
            else {
                tags |= masks[0];
                condition = 0x40;
            }
        } else if (exponent == 0x7fff) {
            tags |= masks[2];
            condition = (!value->low && value->high == 0x80000000UL) ? 5 : 1;
        } else if (!(((unsigned char *)value)[7] & 0x80)) {
            tags |= masks[2];
            condition = 0x44;
        } else {
            condition = 4;
        }
        condition |= (value->exponent >> 15) << 1;
    }
    state->tags = tags;
    state->status = (state->status & 0xb8ff) | (condition << 8);
}




