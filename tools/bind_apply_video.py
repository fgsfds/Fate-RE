"""Bind the complete video menu, command line help and startup argument parser."""
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from bind_melee_group import bind_switch_groups
from context_switch_tables import dispatches
from match_objects import read_object
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

BASE, SIZE, PREFIX = 0x370ee, 1275, 72
HELP, PARSER = 970, 1078
LAYOUT = ((0, PREFIX, HELP, 'apply_video_mode_'),
          (HELP, 0, PARSER, 'print_command_line_help_'),
          (PARSER, 0, SIZE, 'parse_startup_arguments_'))
DATA = {
    **DATA_OFFSETS,
    '_chain_mode_widths': 0x12d48,
    '_chain_mode_heights': 0x12d4e,
    '_chain_resolution_indices': 0x12d54,
    '_vesa_mode_widths': 0x12d60,
    '_vesa_mode_heights': 0x12d64,
    '_vesa_resolution_indices': 0x12d68,
    '_selected_resolution': 0x173d54,
    '_resolution_count': 0x173d56,
    '_video_switch_hint': 0xa89,
    '_video_enter_hint': 0xa91,
    '_video_escape_hint': 0xaba,
    '_video_default_format': 0xae8,
    '_video_arrow_hint': 0xaf6,
    '_video_mode_hint': 0xb13,
    '_video_resolution_hint': 0xb30,
}


def bind(blob, loaded=False, base=BASE):
    result = bind_switch_groups(blob, base=base, loaded=loaded, tables=LAYOUT,
                                dense_counts={0: (6, 6, 6)}, data_targets=DATA,
                                call_targets=FUNCTION_ADDRESSES)
    code, data, refs, calls = result
    if (len(code), len(data), len(refs), len(calls)) != (SIZE, 59, 21, 33):
        raise ValueError('Video group size or fixup counts differ')

    # Decode the unbound CODE so both the switch displacements and the
    # compiler's shared epilogue have object-relative addresses.
    raw = bytes(read_object(blob)[0][1]['data'])
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    decoded = {i.address: i for i in md.disasm(raw[PREFIX:HELP], PREFIX)}
    tables = {start: (24, base + start) for start in range(0, PREFIX, 24)}
    internal = {site: target - base + (0 if loaded else 0x10000)
                for site, target in refs.items()}
    dispatches(raw, decoded, PREFIX, tables, internal)
    parser = list(md.disasm(raw[PARSER:], PARSER))
    if not parser:
        raise ValueError('Missing startup parser')
    last = parser[-1]
    restores = list(decoded.values())[-7:]
    if (last.address + last.size != SIZE or last.mnemonic != 'jmp'
            or len(restores) != 7 or last.operands[0].imm != restores[0].address
            or [(ins.mnemonic, ins.op_str) for ins in restores] != [
                ('pop', reg) for reg in ('ebp', 'edi', 'esi', 'edx', 'ecx', 'ebx')
            ] + [('ret', '')]):
        raise ValueError('Startup parser does not share the menu register restore')
    return result
