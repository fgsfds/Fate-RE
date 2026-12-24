"""Check the entire slope context, including edges across existing C and ASM owners."""
import argparse
from pathlib import Path

from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_GRP_JUMP, CS_OP_IMM

from le_fixups import read_le_fixups
from slope_flow import ENTRY, ENTRY_BYTES, PUBLICS, RUNS
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, verify_leaf_relocations


def verify(image, obj):
    public, size, _ = PUBLICS['grflow']
    body, fields = bind_leaf_details(obj, public, DATA_OFFSETS, address=ENTRY,
                                     functions=FUNCTION_ADDRESSES)
    raw = ENTRY + 0x25600
    if len(body) != size or body != image[raw:raw + size] or len(fields) != 249:
        raise ValueError('Whole slope renderer differs from the linked code')
    verify_leaf_relocations(body, fields, read_le_fixups(image)['pointers'], ENTRY)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    decoder.detail = True
    instructions = list(decoder.disasm(body, ENTRY))
    starts = {i.address for i in instructions}
    if sum(i.size for i in instructions) != size:
        raise ValueError('Incomplete renderer disassembly')
    for ins in instructions:
        if ins.group(CS_GRP_JUMP):
            op = ins.operands[0]
            if op.type != CS_OP_IMM or op.imm not in starts:
                raise ValueError(f'Unexpected slope branch at {ins.address:#x}')
    end = ENTRY_BYTES
    if ENTRY + end not in starts or sum(site < end for site in fields) != 22:
        raise ValueError('Invalid slope entry placement')
    if any(site < end < site + 4 for site in fields):
        raise ValueError('DATA field crosses the tile handoff')
    for offset, length in RUNS:
        if (offset < end or length <= 0 or ENTRY + offset not in starts
                or ENTRY + offset + length not in starts | {ENTRY + size}
                or any(site < offset + length and site + 4 > offset for site in fields)):
            raise ValueError(f'Invalid slope placement at {offset:#x}')
        end = offset + length
    if len(RUNS) != 34 or sum(length for _, length in RUNS) != 114:
        raise ValueError('Slope control flow ownership differs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('object', type=Path)
    args = parser.parse_args()
    verify(args.image.read_bytes(), args.object.read_bytes())
    print('PASS: whole slope renderer, 249 DATA fields, plane selection and 34 control flow placements')
