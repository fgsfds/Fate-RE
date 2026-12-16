/* Extended-precision polynomial coefficients and term selection. */
#pragma data_seg("_TEXT", "CODE")
#pragma pack(push, 1)
typedef struct {
    unsigned long low, high;
    unsigned short exponent;
} Extended80;
#pragma pack(pop)

const Extended80 sine_coefficients[9] = {
    { 0x856a5359UL, 0xca963b81UL, 0x3fce },
    { 0x9dc0f88fUL, 0xd73f9f39UL, 0xbfd6 },
    { 0x43684be5UL, 0xb092309dUL, 0x3fde },
    { 0xaa271c7fUL, 0xd7322b3fUL, 0xbfe5 },
    { 0xb6399c7dUL, 0xb8ef1d2aUL, 0x3fec },
    { 0x0d00d00cUL, 0xd00d00d0UL, 0xbff2 },
    { 0x88888888UL, 0x88888888UL, 0x3ff8 },
    { 0xaaaaaaaaUL, 0xaaaaaaaaUL, 0xbffc },
    { 0x00000000UL, 0x80000000UL, 0x3fff }
};

const Extended80 cosine_coefficients[9] = {
    { 0x9dc0f88fUL, 0xd73f9f39UL, 0x3fd2 },
    { 0x03e4e905UL, 0xc9cba546UL, 0xbfda },
    { 0xc6c4bdaaUL, 0x8f76c77fUL, 0x3fe2 },
    { 0xc4fae397UL, 0x93f27dbbUL, 0xbfe9 },
    { 0x0d00d00dUL, 0xd00d00d0UL, 0x3fef },
    { 0x0b60b60bUL, 0xb60b60b6UL, 0xbff5 },
    { 0xaaaaaaaaUL, 0xaaaaaaaaUL, 0x3ffa },
    { 0x00000000UL, 0x80000000UL, 0xbffe },
    { 0x00000000UL, 0x80000000UL, 0x3fff }
};

const Extended80 exp2_factors[4] = {
    { 0xcc487b15UL, 0x85aac367UL, 0x3fff },
    { 0xea8bd6e7UL, 0x8b95c1e3UL, 0x3fff },
    { 0x8db8a96fUL, 0x9837f051UL, 0x3fff },
    { 0xf9de6484UL, 0xb504f333UL, 0x3fff }
};

const Extended80 log_denominator[3] = {
    { 0xb5e946e9UL, 0xca20ad9aUL, 0xbffe },
    { 0xb57f6509UL, 0x83125100UL, 0x4003 },
    { 0x9dacd228UL, 0x803ff895UL, 0xc005 }
};

const Extended80 log_numerator[4] = {
    { 0x00000000UL, 0x80000000UL, 0x3fff },
    { 0x3e7076bbUL, 0x8eac025bUL, 0xc004 },
    { 0xa933ef60UL, 0x9c041fd0UL, 0x4007 },
    { 0x6c83bb96UL, 0xc05ff4e0UL, 0xc008 }
};

const unsigned short trig_coefficient_skip[9] = { 0, 1, 2, 3, 4, 4, 5, 5, 6 };
#pragma data_seg()
