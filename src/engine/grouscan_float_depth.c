/* Reuse the rasterizer's depth scratch dword as a single-precision value. */
typedef union {
    long integer;
    float real;
} slope_depth_t;

extern volatile slope_depth_t slope_depth;

void encode_slope_depth(void)
{
    slope_depth.real = (float)slope_depth.integer;
}
