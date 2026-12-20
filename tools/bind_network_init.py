"""Bind one Watcom network group without changing any internal branch."""
from bind_melee_group import bind_switch_groups
from omf_fixups import read_fixups

BASE, SIZE = 0x4152a, 1972
TABLES = ((0, 24, 293, 'initialize_network_'),
          (293, 0, 337, 'uninitmultiplayers_'),
          (337, 0, 362, 'close_ipx_socket_'),
          (362, 0, 1307, 'initialize_ipx_'),
          (1308, 16, SIZE, 'initialize_serial_network_'))
DATA = {
    '_transport': 0x13cde,
    '_connecthead': 0x19028a,
    '_connectpoint2': 0x18fd78,
    '_connectnum': 0x186d48,
    '_numplayers': 0x13ce0,
    '_ipx_missing_error': 0x18cc,
    '_ipx_socket_error': 0x18e2,
    '_rmoffset32': 0x18fdc0,
    '_ipx_allocation_error': 0x18fe,
    '_ecbget': 0x18fde4,
    '_ecbput': 0x18fde0,
    '_ipxin': 0x18fdd4,
    '_ipxout': 0x18fdac,
    '_messin': 0x18fda0,
    '_messout': 0x18fd98,
    '_tempinbuf': 0x18fda4,
    '_tempoutbuf': 0x18fd9c,
    '_rmnethandler': 0x18fdb0,
    '_netinbufplc': 0x18fdb8,
    '_rmsegment16': 0x18fdec,
    '_netinbufend': 0x18fda8,
    '_netinbuf': 0x18fdb4,
    '_rmnetbuffer': 0x13e66,
    '_socket': 0x13e64,
    '_mycompaddr': 0x18fdc4,
    '_mypriority': 0x18fe0c,
    '_myconnectnum': 0x18fe30,
    '_netincnt': 0x186d38,
    '_netoutcnt_backing': 0x186e47,
    '_omessnum_backing': 0x18f6d6,
    '_omessleng_backing': 0x18f6f0,
    '_omessconnectindex_backing': 0x186cb0,
    '_comnum': 0x18fe10,
    '_comrateoption': 0x13cdf,
    '_comvect': 0x18fe04,
    '_incnt': 0x18fe00,
    '_inbufplc': 0x18fdbc,
    '_outcnt': 0x18fe14,
    '_inbufend': 0x18fdf0,
    '_outbufplc': 0x18fdd8,
    '_outbufend': 0x18fdd0,
    '_comport': 0x18fde8,
    '_comspeed': 0x18fe28,
    '_comtype': 0x18fdf8,
    '_comescape': 0x18fdfc,
    '_comreset': 0x18fe2c,
    '_comerror': 0x18fe1c,
    '_comresend': 0x18fdf4,
    '_syncbufleng': 0x18fe38,
}
CALLS = {
    'initcrc_': 0x42f1a,
    'printf_': 0x40bb4,
    'exit_': 0x60353,
    'convalloc32_': 0x42fbb,
    'memcpy_': 0x63245,
    'simulate_network_interrupt_': 0x42ffc,
    'netinitconnection_': 0x42319,
    'installbicomhandlers_': 0x430cc,
    'inp_': 0x6326a,
    '_disable_': 0x603dc,
    '_enable_': 0x60409,
    'shutdown_serial_network_': 0x41cde,
}


def bind(blob, loaded=False):
    result = bind_switch_groups(blob, base=BASE, loaded=loaded, tables=TABLES,
                                data_targets=DATA, call_targets=CALLS)
    code = result[0]
    # Shutdown reuses the preceding RET and otherwise falls through to
    # close_ipx_socket. Serial setup reuses IPX's five-pop return.
    fields = {i for fix in read_fixups(blob) if fix.segment == 1
              for i in range(fix.offset, fix.offset + fix.width)}
    if len(code) != SIZE:
        raise ValueError('Network compiler group extent differs')
    for site, expected in ((292, b'\xc3'), (1301, bytes.fromhex('5d5e5a595bc390'))):
        if (code[site:site + len(expected)] != expected
                or fields.intersection(range(site, site + len(expected)))):
            raise ValueError('Network return or compiler alignment differs')
    for site, opcode, width, target in ((301, 0x7e, 1, 292), (335, 0x7c, 1, 292),
                                        (1350, 0xeb, 1, 1301), (1967, 0xe9, 4, 1301)):
        end = site + 1 + width
        if (code[site] != opcode or fields.intersection(range(site, end))
                or end + int.from_bytes(code[site + 1:end], 'little', signed=True) != target):
            raise ValueError('Network shared return branch differs')
    return result
