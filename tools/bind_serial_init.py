"""Place only the serial initializer; discard its historical IPX context.

Both branch opcodes and the compiler-local shared epilogue are validated.
Only relative displacement operands change when that epilogue moves to the
original assembly IPX routine. No instruction is replaced or synthesized.
"""
from omf_fixups import read_fixups

BASE, SIZE, PREFIX = 0x41a46, 664, 16
CONTEXT_END, COMPILED_ENTRY, EPILOGUE = 944, 960, 938
DATA = {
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
    'convalloc32_': 0x42fbb,
    'printf_': 0x40bb4,
    'memcpy_': 0x63245,
    'simulate_network_interrupt_': 0x42ffc,
    'netinitconnection_': 0x42319,
    'installbicomhandlers_': 0x430cc,
    'inp_': 0x6326a,
    '_disable_': 0x603dc,
    '_enable_': 0x60409,
}

IPX_CONTEXT_SLICES = {
    'ipx_missing_driver_guard_': (0, 20, 0x41694),
    'ipx_context_driver_probe_args_': (0x19, 0x24, 0x416ad),
    'ipx_context_driver_probe_result_': (0x28, 0x32, 0x416ba),
    'ipx_context_allocate_layout_': (0x34, 0xf4, 0x416c6),
    'ipx_context_interrupt_args_': (0x127, 0x138, 0x417b9),
    'ipx_context_peer_id_': (0x17d, 0x18e, 0x41811),
    'ipx_context_simulate_packet_': (0x138, 0x172, 0x417ca),
    'ipx_context_socket_open_args_': (0xfb, 0x104, 0x4178d),
    'ipx_context_socket_failure_': (0x10b, 0x11a, 0x4179d),
    'ipx_context_packet_indices_': (0x1ad, 0x1ce, 0x41843),
    'ipx_context_peer_receive_setup_': (0x1d8, 0x2e1, 0x4186e),
    'ipx_context_receive_ecb_tail_': (0x2f6, 0x3aa, 0x4198b),
}
PUBLICS = ('ipx_compilation_context_',)
FUNCTIONS = CALLS
EXTERNAL_CODE = {}


def bind_switch_groups(*args, **kwargs):
    from bind_melee_group import bind_switch_groups as bind
    return bind(*args, **kwargs)


def bind(blob, loaded=False):
    context_base = BASE - CONTEXT_END
    code, data_refs, code_refs, calls = bind_switch_groups(
        blob, base=context_base, loaded=loaded,
        tables=((0, 0, CONTEXT_END, 'ipx_compilation_context_'),
                (CONTEXT_END, PREFIX, None, 'initialize_serial_network_')),
        data_targets=DATA, call_targets=CALLS)
    code = bytearray(code)
    if len(code) != CONTEXT_END + SIZE:
        raise ValueError('Serial compiler group extent differs')
    if code[EPILOGUE:EPILOGUE + 6] != bytes.fromhex('5d5e5a595bc3'):
        raise ValueError('Serial shared epilogue differs')
    fields = {site for fix in read_fixups(blob) if fix.segment == 1
              for site in range(fix.offset, fix.offset + fix.width)}
    for site, opcode, width in ((COMPILED_ENTRY + 26, 0xeb, 1),
                                 (COMPILED_ENTRY + 643, 0xe9, 4)):
        end = site + 1 + width
        if code[site] != opcode or fields.intersection(range(site, end)):
            raise ValueError('Serial shared-return opcode/fixup differs')
        displacement = int.from_bytes(code[site + 1:end], 'little', signed=True)
        if end + displacement != EPILOGUE:
            raise ValueError('Serial shared-return target differs')
        code[site + 1:end] = (0x41a3f - (context_base + end)).to_bytes(
            width, 'little', signed=True)
    def selected(refs):
        return {site - CONTEXT_END: value for site, value in refs.items()
                if site >= CONTEXT_END}
    return (bytes(code[CONTEXT_END:]), selected(data_refs), selected(code_refs),
            selected(calls))


def bind_section(blob, symbol, *, address=None, code_bindings=None):
    """Bind one exact IPX context slice for C attribution and leaf probes."""
    if symbol not in IPX_CONTEXT_SLICES or code_bindings is None or code_bindings:
        raise ValueError('Unknown IPX section or stale CODE bindings')
    start, end, expected_address = IPX_CONTEXT_SLICES[symbol]
    if address != expected_address:
        raise ValueError('IPX section placement differs')
    code, data_refs, code_refs, _ = bind_switch_groups(
        blob, base=address - start, loaded=False,
        tables=((0, 0, CONTEXT_END, 'ipx_compilation_context_'),
                (CONTEXT_END, PREFIX, None, 'initialize_serial_network_')),
        data_targets=DATA, call_targets=CALLS)
    if len(code) != CONTEXT_END + SIZE:
        raise ValueError('Serial compiler group extent differs')
    if code[EPILOGUE:EPILOGUE + 6] != bytes.fromhex('5d5e5a595bc3'):
        raise ValueError('Serial shared epilogue differs')
    for fix in read_fixups(blob):
        if fix.segment == 1 and (
                fix.offset < start < fix.offset + fix.width
                or fix.offset < end < fix.offset + fix.width):
            raise ValueError('IPX section boundary splits a relocation')
    def selected(refs):
        return {site - start: value for site, value in refs.items()
                if start <= site < end}
    code_bindings.update(selected(code_refs))
    return bytes(code[start:end]), selected(data_refs)
