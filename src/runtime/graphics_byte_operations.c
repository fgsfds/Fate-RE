/* Byte operations on packed graphics register values. */
typedef union { unsigned full; unsigned char bytes[4]; } GraphicsBytes;

unsigned invert_ch(unsigned x);
#pragma aux invert_ch parm [ecx] value [ecx] modify exact [ecx];
unsigned invert_ch(unsigned x)
{
    GraphicsBytes v;
    v.full = x;
    v.bytes[1] = ~v.bytes[1];
    return v.full;
}

unsigned invert_ah(unsigned x);
#pragma aux invert_ah parm [eax] value [eax] modify exact [eax];
unsigned invert_ah(unsigned x)
{
    GraphicsBytes v;
    v.full = x;
    v.bytes[1] = ~v.bytes[1];
    return v.full;
}

unsigned inc_al(unsigned x);
#pragma aux inc_al parm [eax] value [eax] modify exact [eax];
unsigned inc_al(unsigned x)
{
    GraphicsBytes v;
    v.full = x;
    ++v.bytes[0];
    return v.full;
}

unsigned dec_al(unsigned x);
#pragma aux dec_al parm [eax] value [eax] modify exact [eax];
unsigned dec_al(unsigned x)
{
    GraphicsBytes v;
    v.full = x;
    --v.bytes[0];
    return v.full;
}

unsigned clear_ah(unsigned x);
#pragma aux clear_ah parm [eax] value [eax] modify exact [eax];
unsigned clear_ah(unsigned x)
{
    GraphicsBytes v;
    v.full = x;
    v.bytes[1] = 0;
    return v.full;
}

unsigned mask_al(unsigned x);
#pragma aux mask_al parm [eax] value [eax] modify exact [eax];
unsigned mask_al(unsigned x)
{
    GraphicsBytes v;
    v.full = x;
    v.bytes[0] &= 15;
    return v.full;
}

unsigned mask_high_al(unsigned x);
#pragma aux mask_high_al parm [eax] value [eax] modify exact [eax];
unsigned mask_high_al(unsigned x)
{
    GraphicsBytes v;
    v.full = x;
    v.bytes[0] &= 240;
    return v.full;
}

