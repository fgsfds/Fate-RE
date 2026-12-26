"""Bind the console, setup dialogs and launch arguments as one Watcom unit."""
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

from bind_melee_group import bind_switch_groups
from context_switch_tables import dispatches
from match_objects import read_object
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES

BASE, SIZE = 0x36ac2, 2855
DEFAULT = 0x2694a
PROMPT_TABLE, PROMPT, SETTINGS, HELP_TEXT = 560, 584, 1201, 1469
MENU, APPLY, HELP, PARSER = 1580, 1652, 2550, 2658
TABLE = 'compiler-generated jump table'
PARTS = (
    (0, 29, 'restore_text_video_mode_', None, 3),
    (29, 76, 'print_video_text_', None, 0),
    (76, 168, 'print_video_text_at_', None, 0),
    (168, 306, 'initialize_video_console_', None, 3),
    (306, 314, 'video_mode_name_', None, 1),
    (314, 316, None, 'compiler alignment', 0),
    (316, 340, None, TABLE, 6),
    (340, 559, 'parse_video_mode_', None, 8),
    (559, PROMPT_TABLE, None, 'compiler alignment', 0),
    (PROMPT_TABLE, PROMPT, None, TABLE, 6),
    (PROMPT, SETTINGS, 'prompt_video_mode_', None, 29),
    (SETTINGS, HELP_TEXT, 'prompt_video_settings_', None, 6),
    (HELP_TEXT, 1578, 'print_video_settings_help_', None, 9),
    (1578, MENU, None, 'compiler alignment', 0),
    (MENU, MENU + 24, None, TABLE, 6),
    (MENU + 24, MENU + 48, None, TABLE, 6),
    (MENU + 48, APPLY, None, TABLE, 6),
    (APPLY, HELP, 'apply_video_mode_', None, 49),
    (HELP, PARSER, 'print_command_line_help_', None, 7),
    (PARSER, SIZE, 'parse_startup_arguments_', None, 6),
)
PREFIXES = {340: 24, PROMPT: 24, APPLY: 72}
LAYOUT = tuple((entry - PREFIXES.get(entry, 0), PREFIXES.get(entry, 0), end, name)
               for entry, end, name, _, _ in PARTS if name)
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
    '_video_resolution_header': 0x9e3,
    '_video_resolution_blank': 0x9eb,
    '_video_resolution_row': 0x9fd,
    '_video_resolution_footer': 0xa0d,
}


def relocated(address, base):
    """Move callbacks defined by this unit along with its code."""
    return address + (base - BASE) if BASE <= address < BASE + SIZE else address


def bind(blob, loaded=False, base=BASE):
    result = bind_switch_groups(blob, base=base, loaded=loaded, tables=LAYOUT,
                                dense_counts={MENU: (6, 6, 6)}, data_targets=DATA,
                                call_targets=FUNCTION_ADDRESSES,
                                external_code={'_video_mode_default': (DEFAULT, (0, 4, 6))})
    code, data, refs, calls = result
    if (len(code), len(data), len(refs), len(calls)) != (SIZE, 113, 38, 80):
        raise ValueError('Video group size or fixup counts differ')
    if code[314:316] != code[1578:1580] or code[314:316] != b'\x8b\xc0' or code[559] != 0x90:
        raise ValueError('Unexpected video switch alignment')

    # Decode the unbound CODE so both the switch displacements and the
    # compiler's shared epilogue have object-relative addresses.
    raw = bytes(read_object(blob)[0][1]['data'])
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    decoded = {i.address: i for i in md.disasm(raw[APPLY:HELP], APPLY)}
    tables = {start: (24, base + start) for start in range(MENU, APPLY, 24)}
    internal = {site: target - base + (0 if loaded else 0x10000)
                for site, target in refs.items() if MENU <= site < HELP}
    dispatches(raw, decoded, APPLY, tables, internal)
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
