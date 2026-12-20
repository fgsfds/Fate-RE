"""Check the complete startup actor initializer at original and displaced CODE."""
import hashlib
from pathlib import Path
import struct
import sys

import check_board_actor_groups as actor
from check_board_actor_direct import FIELDS
from check_start_hook import DS, image
from compare_exe import TARGET_SHA256

# Digest of ordered (DATA offset, width, unsigned value) triples in the reference.
TRACE = '1d71e498a31363dbab2d789197befdfbb4944f6fff53c8bf0135bf9064cb3e39'
FIELDS_BY_ADDRESS = {
    (DS + offset + slot*stride, width): (slot, name)
    for name, (offset, stride, _, width) in FIELDS.items() for slot in range(501)
}


def check_stores(memory, result):
    data, writes, registers, flags, depth, _ = result
    assert registers[0] == 192 and flags == 0x206 and depth == 24
    assert len(writes) == 3079
    enabled = DS + FIELDS['actor_enabled'][0]
    assert writes[:501] == [(enabled + i, 1, 255) for i in range(501)]
    touched = {}
    for address, width, _ in writes[501:]:
        slot, field = FIELDS_BY_ADDRESS[address, width]
        row = touched.setdefault(slot, set())
        assert field not in row
        row.add(field)
    mandatory = set(FIELDS) - {'saved_z', 'tile6'}
    assert len(touched) == 115 and all(mandatory <= row for row in touched.values())
    assert sum('saved_z' in row for row in touched.values()) == 11
    assert sum('tile6' in row for row in touched.values()) == 37
    expected = bytearray(memory[DS:DS+actor.DATA_SIZE])
    digest = hashlib.sha256()
    for address, width, value in writes:
        offset = address - DS
        expected[offset:offset+width] = value.to_bytes(width, 'little')
        digest.update(struct.pack('<III', offset, width, value))
    assert digest.hexdigest() == TRACE and data == expected


def main(exe, build):
    assert hashlib.sha256(exe).hexdigest() == TARGET_SHA256
    original = image(exe)
    address = 0x1e91a
    reference = bytes(original[address:address+32303])
    _, compiled = actor.bind_initializer(exe, build)
    assert compiled == reference

    def run(body, pc):
        visited = set()
        result = actor.execute(memory, registers, flags, body, pc, function=True, full=True,
                               relocated_initializer=True,
                               watch=lambda cpu, where: visited.add(where - pc))
        assert len(visited) == 7441 and result[2][1:] == registers[1:]
        return result, visited

    for number, flags in ((0, 0x202), (3, 0xad7), (7, 0x202)):
        memory, registers = actor.seed(original, number)
        expected = run(reference, address)
        check_stores(memory, expected[0])
        for pc in (address, 0x330000):
            assert run(compiled, pc) == expected
    print('PASS initialize_board_actors: 32303 native bytes, 2579 DATA sites, '
          '115 actors, 3079 stores, 7441 instructions, 3 seeds at 2 addresses')


if __name__ == '__main__':
    main(Path(sys.argv[1]).read_bytes(), Path(sys.argv[2]))
