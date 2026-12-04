"""Verify the opaque-wall tile cache and endpoint rejection."""

from check_maskwallscan_entry import main


if __name__ == '__main__':
    main(entry=0x48586, next_address=0x48663,
         mutations=((0x485c9, 0x72, 0), (0x485f2, 0x8f, 4),
                    (0x48617, 0x7f, 2), (0x4865c, 0x74, 1)))
