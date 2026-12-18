/* Update the offset half of a banked cursor without changing its segment. */
typedef union {
    unsigned full;
    unsigned short words[2];
} BankCursor;

unsigned bank_cursor_up_128(unsigned cursor);
#pragma aux bank_cursor_up_128 parm [edi] value [edi] modify exact [edi];
unsigned bank_cursor_up_128(unsigned cursor)
{
    BankCursor value;
    value.full = cursor;
    value.words[0] -= 128;
    return value.full;
}

unsigned bank_cursor_down_128(unsigned cursor);
#pragma aux bank_cursor_down_128 parm [edi] value [edi] modify exact [edi];
unsigned bank_cursor_down_128(unsigned cursor)
{
    BankCursor value;
    value.full = cursor;
    value.words[0] += 128;
    return value.full;
}

unsigned bank_cursor_up_640(unsigned cursor);
#pragma aux bank_cursor_up_640 parm [edi] value [edi] modify exact [edi];
unsigned bank_cursor_up_640(unsigned cursor)
{
    BankCursor value;
    value.full = cursor;
    value.words[0] -= 640;
    return value.full;
}

unsigned bank_cursor_down_640(unsigned cursor);
#pragma aux bank_cursor_down_640 parm [edi] value [edi] modify exact [edi];
unsigned bank_cursor_down_640(unsigned cursor)
{
    BankCursor value;
    value.full = cursor;
    value.words[0] += 640;
    return value.full;
}

unsigned bank_cursor_up_800(unsigned cursor);
#pragma aux bank_cursor_up_800 parm [edi] value [edi] modify exact [edi];
unsigned bank_cursor_up_800(unsigned cursor)
{
    BankCursor value;
    value.full = cursor;
    value.words[0] -= 800;
    return value.full;
}

unsigned bank_cursor_down_800(unsigned cursor);
#pragma aux bank_cursor_down_800 parm [edi] value [edi] modify exact [edi];
unsigned bank_cursor_down_800(unsigned cursor)
{
    BankCursor value;
    value.full = cursor;
    value.words[0] += 800;
    return value.full;
}

unsigned bank_cursor_up_1024(unsigned cursor);
#pragma aux bank_cursor_up_1024 parm [edi] value [edi] modify exact [edi];
unsigned bank_cursor_up_1024(unsigned cursor)
{
    BankCursor value;
    value.full = cursor;
    value.words[0] -= 1024;
    return value.full;
}

