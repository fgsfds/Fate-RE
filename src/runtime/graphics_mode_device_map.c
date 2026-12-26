#include "gfxmode.h"

/* Every adapter exposes a vector of twenty callback addresses. */
typedef void (*DeviceCallbacks[20])(void);
extern DeviceCallbacks graphics_cga_devices[3];
extern DeviceCallbacks graphics_hercules_device[1];
extern DeviceCallbacks graphics_planar_devices[8];
extern DeviceCallbacks graphics_banked_devices[5];

#define DEVICE(table, index) ((const struct graphics_device *)&table[index])

union video_mode_map video_device_table = { {
    { 0x00, DEVICE(graphics_cga_devices, 2) },
    { 0x01, DEVICE(graphics_cga_devices, 2) },
    { 0x02, DEVICE(graphics_cga_devices, 2) },
    { 0x03, DEVICE(graphics_cga_devices, 2) },
    { 0x04, DEVICE(graphics_cga_devices, 0) },
    { 0x05, DEVICE(graphics_cga_devices, 0) },
    { 0x06, DEVICE(graphics_cga_devices, 1) },
    { 0x07, DEVICE(graphics_cga_devices, 2) },
    { 0x0b, DEVICE(graphics_hercules_device, 0) },
    { 0x0d, DEVICE(graphics_planar_devices, 0) },
    { 0x0e, DEVICE(graphics_planar_devices, 1) },
    { 0x0f, DEVICE(graphics_planar_devices, 2) },
    { 0x10, DEVICE(graphics_planar_devices, 3) },
    { 0x11, DEVICE(graphics_planar_devices, 5) },
    { 0x12, DEVICE(graphics_planar_devices, 6) },
    { 0x13, DEVICE(graphics_planar_devices, 7) },
    { 0x100, DEVICE(graphics_banked_devices, 0) },
    { 0x101, DEVICE(graphics_banked_devices, 0) },
    { 0x102, DEVICE(graphics_banked_devices, 1) },
    { 0x103, DEVICE(graphics_banked_devices, 2) },
    { 0x104, DEVICE(graphics_banked_devices, 3) },
    { 0x105, DEVICE(graphics_banked_devices, 4) },
    { -1, 0 }
} };
