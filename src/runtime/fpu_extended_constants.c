/* Extended-precision coefficients for the reduced arctangent. */
#pragma data_seg("_TEXT", "CODE")
#pragma pack(push, 1)
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} Extended80;
#pragma pack(pop)

const Extended80 x87_positive_zero = { 0, 0, 0 };
const Extended80 atan_coefficients[9] = {
    { 0xc0e6184eUL, 0xb5d1c7e4UL, 0x3ffa },
    { 0x08010b29UL, 0x84c69b08UL, 0xbffb },
    { 0x6cc5261aUL, 0x9d46022eUL, 0x3ffb },
    { 0x0a6b982aUL, 0xba2bb99dUL, 0xbffb },
    { 0x952b0171UL, 0xe38e2727UL, 0x3ffb },
    { 0xdd9c68fcUL, 0x92492472UL, 0xbffc },
    { 0x94ebadc1UL, 0xccccccccUL, 0x3ffc },
    { 0xaa9781f2UL, 0xaaaaaaaaUL, 0xbffd },
    { 0, 0x80000000UL, 0x3fff }
};
#pragma data_seg()
