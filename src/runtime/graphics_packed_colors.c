/* Repeat a two-bit color four times to fill a packed byte. */
#pragma data_seg("_TEXT", "CODE")
#define REPEAT_PIXEL(color) ((color) * 0x55)
const unsigned char packed_span_colors[4] = {
    REPEAT_PIXEL(0), REPEAT_PIXEL(1), REPEAT_PIXEL(2), REPEAT_PIXEL(3)
};
#pragma data_seg()
