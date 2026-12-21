"""Cross-check Mode X inline ranges against the decoded VGA reads."""
from collections import Counter

from compare_watcom_markers import decode


def verify_mode_x(original, invocation_ranges):
    instructions = decode(original, 'setxmode_', False, ()).instructions
    ports = [i for i in instructions if i.mnemonic in ('in', 'out')]
    if Counter(bytes(i.bytes) for i in ports) != {b'\xec': 13, b'\xee': 15, b'\x66\xef': 92}:
        raise ValueError('Mode X port sequence changed')
    reads = [(i.address, i.address + i.size) for i in ports if i.mnemonic == 'in']
    if sorted(invocation_ranges) != reads:
        raise ValueError('Mode X markers must cover just the byte reads')
