"""Verify the gameplay and network link without executing its hosts."""
from hashlib import sha256

import check_netlink as net
from check_library import Archive, LEGACY
from verify import require


# CODE size, CODE publics, absolute fields, relative fields, demo address.
UNITS = {
    'add': (88, 1, 8, 2, 0x134c2),
    'movelist': (405, 1, 22, 4, 0x1351a),
    'inpsnap': (129, 1, 15, 0, 0x2d1bd),
    'procfram': (732, 1, 64, 6, 0x2d23e),
    'inp100': (3097, 1, 278, 3, 0x2d51a),
    'faketick': (1347, 1, 134, 6, 0x31ec4),
    'recvpkt': (916, 1, 65, 4, 0x32407),
    'ov100': (4638, 1, 108, 9, 0x3279b),
    'mvspr': (311, 1, 8, 3, 0x339b9),
    'netrsync': (335, 1, 25, 4, 0x33af0),
    'gamesum': (1490, 1, 71, 0, 0x33c3f),
    'boardfin': (723, 1, 38, 6, 0x34211),
}
CRT = ('disable', 'enable', 'sprintf', 'rand', 'exit', 'open', 'read', 'close', 'lseek', 'min',
       'filelen', 'memcpy', 'inp', 'cstrt386', 'int386', 'set386', 'intx386', 'segread',
       'nmalloc', 'nfree', 'prtf', 'isatt', 'seterrno', 'dosret', 'umaskval', 'iomode', 'iob',
       '_clse', 'cmain386', 'inirt386', 'seg386', 'crwd386', '__stos', 'intxa386', 'memalloc',
       'grownear', 'nmemneed', 'heapmod', 'itoa', 'noefgfmt', 'ltoa', 'toupper', 'errno',
       'stinit', 'stack386', 'cinit', '___argc', 'minreal', 'heapen', 'sbrk386', 'amblksiz',
       'xmsg', 'initfile', 'ioexit', 'enterdb', 'allocfp', 'fclose', 'gtpid', 'flush', 'ftell',
       'remove', 'qwrit', 'tell', 'unlnk')
ALIASES = {
    **net.ALIASES,
    'format_listed_sprite_error_': 'sprintf_', 'report_listed_sprite_error_': 'report_game_error_',
    '_listed_sprite_records': '_sprite', '_event_queue': '_generated_checksum',
    '_view_adjustment': '_player_horizon', '_map_sprite_type_by_status': '_frame_status_mask',
    '_show_2d_walls': '_show2dwall', '_show_2d_sprites': '_show2dsprite',
}
SIGNATURE = 'e2b1133997135017d89332dd19715c8ce076251eaadd2e1c367b7705177d4734'
IMAGE = 'd800af8ea61ef1e77e38915769b527f8707666ed04a245f7ca2bd95a4d7fa9a2'


def verify(stage, rekit, reference, controls=None):
    require(sha256((stage / 'lib386/dos/clib3r.lib').read_bytes()).hexdigest() == LEGACY,
            'The input and overlay controls require the 10.0a kit')
    trial = Archive('syncplay', net.UNITS, CRT,
                    {'nethost.obj': (88, 0x16606), 'synchost.obj': (165, 0x1665e)},
                    (32, 72, 349), direct={**UNITS, **net.DIRECT}, aliases=ALIASES,
                    control_paths={'inp100': 'wat100a/inp100.obj', 'ov100': 'wat100a/ov100.obj'},
                    library='netlink.lib', alias_files=('netalias.rsp', 'syncbind.rsp'))
    # Keep all 62 network calls and compare all 15 additional destinations
    # by object and local offset across the three separated gameplay ranges.
    return net.check_link(stage, rekit, reference, controls, trial, header=10832, pages=11,
                          count=1730, cross=0, digest=IMAGE, expected_signature=SIGNATURE,
                          provider_counts=(348, 333), calls=77, linked_rejections=1)


if __name__ == '__main__':
    net.run(__doc__, verify, (*UNITS, 'synchost'))
