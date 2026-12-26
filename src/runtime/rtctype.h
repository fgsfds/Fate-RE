enum {
    RT_CONTROL = 0x01,
    RT_SPACE   = 0x02,
    RT_PUNCT   = 0x04,
    RT_PRINT   = 0x08,
    RT_HEX     = 0x10,
    RT_DIGIT   = 0x20,
    RT_UPPER   = 0x40,
    RT_LOWER   = 0x80
};

extern const unsigned char _IsTable[257];
