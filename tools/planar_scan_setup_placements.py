"""Native register loads in the VGA planar scan setup."""

CONTEXTS = {
    'configure_plane_scan_left_': (22, '9c5b4ceabf889a83dfe9ca42cecd1b906a64a84a85692ae603ec1a5245e44bba'),
    'configure_plane_scan_right_': (13, 'aeff48a542ba7a1c0af63a142624d9e6206406060cb20897bd929aa3232701da'),
}


def placements():
    left = 'configure_plane_scan_left_'
    right = 'configure_plane_scan_right_'
    for base, mode, final_index in ((0x97bf9, right, 17), (0x97c49, left, 19),
                                    (0x97c85, right, 17), (0x97cfc, right, 19)):
        for delta, public, offset in ((7, left, 5), (11, mode, 9),
                                      (13, left, 11), (final_index, left, 17)):
            yield base + delta, public, offset, offset + 2
