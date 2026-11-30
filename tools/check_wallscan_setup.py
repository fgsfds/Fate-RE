"""Verify opaque-wall lanes, texture dimensions, and rasterizer setup."""

from check_maskwallscan_setup import main


if __name__ == '__main__':
    main(entry=0x48663, continuation=0x48777, setup=0x742d0, lane_offset=0x60,
         mutations=((0x4866a, 0x75, 0), (0x4869e, 0x7c, 3),
                    (0x48709, 0x75, 0), (0x48740, 0x75, 2),
                    (0x4876c, 0xb7, 4)))
