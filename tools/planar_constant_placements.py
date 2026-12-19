"""Native byte loads in planar graphics scans."""

CONTEXTS = {
    'planar_count_two_': '1e90297ec6ceb2cf919285868f91be58d79ea20b0077c56b2bb739c1f466278a',
    'planar_count_four_': '698071a99101b2fbebff1c7516de275035c2e061ceae0e5f073588454ebe1f68',
    'planar_mask_alternate_': 'cfa17be2e1c6cfb7cca9db6c2d419c6ae530210f78b5691d9ff540f0065f5f91',
    'planar_read_mode_': 'e30d8aed71180a520ca2ad30a7ecc3f7f91cd43c1eb22d9d905450ae8d88a78f',
}

PLACEMENTS = (
    (0x97c0e, 'planar_read_mode_'),
    (0x97c46, 'planar_count_four_'),
    (0x97c9a, 'planar_read_mode_'),
    (0x97ccc, 'planar_mask_alternate_'),
    (0x97cf9, 'planar_count_four_'),
)
