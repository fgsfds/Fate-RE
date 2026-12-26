"""Check complete stream and descriptor objects, calls and global references."""
from dataclasses import dataclass, field
from itertools import product

from capstone import Cs, CS_ARCH_X86, CS_MODE_32, CS_GRP_CALL, CS_GRP_JUMP
from capstone.x86 import X86_OP_IMM

from check_runtime_copy_interiors import (
    COUNTS, add_prefix_fixup, exercise as exercise_copy, mutate_code, mutate_external,
)
from le_fixups import read_le_fixups
from verify_c_leaf import (
    DATA_OFFSETS, FUNCTION_ADDRESSES, bind_leaf_details, parsed_leaf_object, verify_leaf_relocations,
)
from verify_c_suite import verify_group_layout


@dataclass(frozen=True)
class StreamObject:
    symbol: str
    base: int
    size: int
    calls: tuple
    data: tuple = field(default=(), kw_only=True)
    tail: tuple = field(default=(), kw_only=True)

    @property
    def raw(self):
        return self.base + 0x25600

    def bind(self, image, obj):
        """Require a single complete code contribution with the original call sites."""
        layout = ((self.symbol, 0), *self.tail)
        verify_group_layout(obj, self.size, layout)
        segments, _, externals, groups, fixups = parsed_leaf_object(obj)
        # The /ms library members specify the target itself as the frame.
        data_sites = dict(self.data)
        if groups or any(
                f.segment != 1 or f.width != 4 or f.location != 9 or
                f.relative == (f.offset in data_sites) or f.frame != (5, None) or f.target[0] != 2 or
                not 0 < f.target[1] < len(externals) or f.displacement for f in fixups):
            raise ValueError(f'Unexpected {self.symbol} fixup kind')
        fields = tuple((f.offset, externals[f.target[1]]) for f in fixups)
        if tuple(pair for pair in fields if pair[0] in data_sites) != self.data:
            raise ValueError(f'Changed {self.symbol} data sites')
        if tuple(pair for pair in fields if pair[0] not in data_sites) != self.calls:
            raise ValueError(f'Changed {self.symbol} call sites')
        if any(segments[1]['data'][site:site + 4] != bytes(4) for site, _ in fields):
            raise ValueError(f'Changed {self.symbol} code')
        body, refs = bytearray(), {}
        for name, offset in layout:
            if len(body) != offset:
                raise ValueError(f'Noncontiguous {self.symbol} code')
            code, pointers = bind_leaf_details(obj, name, DATA_OFFSETS, address=self.base + offset,
                                               functions=FUNCTION_ADDRESSES)
            refs.update((offset + site, target) for site, target in pointers.items())
            body.extend(code)
        expected = {i: DATA_OFFSETS[symbol] for i, symbol in self.data}
        if refs != expected or len(body) != self.size or body != image[self.raw:self.raw + self.size]:
            raise ValueError(f'Changed {self.symbol} code')
        verify_leaf_relocations(body, refs, read_le_fixups(image)['pointers'], self.base)
        return bytes(body)

    def check_frame(self, image, obj):
        # Change the first call to an explicit segment frame. Keep its
        # destination, width and addend intact so the bytes still agree.
        at = 0
        while at < len(obj):
            end = at + 3 + int.from_bytes(obj[at + 1:at + 3], 'little')
            if obj[at] == 0x9d:
                data = obj[at + 3:end - 1]
                assert data[0] == 0xa4 and data[2] == 0x56
                data = data[:2] + bytes.fromhex('06 01') + data[3:]
                changed = bytes([0x9d]) + (len(data) + 1).to_bytes(2, 'little') + data
                changed += bytes([-sum(changed) & 255])
                try:
                    self.bind(image, obj[:at] + changed + obj[end:])
                except ValueError as error:
                    assert str(error) == f'Unexpected {self.symbol} fixup kind', str(error)
                    return
                raise AssertionError(f'Accepted wrong frame for {self.symbol}')
            at = end
        raise AssertionError(f'Missing FIXUPP32 record for {self.symbol}')


@dataclass(frozen=True)
class StreamItems(StreamObject):
    copy: int
    # Include local data operations that would escape a branch-only corruption test.
    extra_sites: tuple

    def check_copy(self, image, obj, body):
        """Reject jumps into the intrinsic, edits to every edge and changes to OMF bindings."""
        dis = Cs(CS_ARCH_X86, CS_MODE_32)
        dis.detail = True
        instructions = list(dis.disasm(body, self.base))
        start = self.base + self.copy
        end = start + 22
        boundaries = {ins.address for ins in instructions}
        assert sum(ins.size for ins in instructions) == self.size and {start, end} <= boundaries
        sites = {0, self.copy, self.copy + 21, self.size - 1, *self.extra_sites}
        for ins in instructions:
            if ins.group(CS_GRP_JUMP) or ins.group(CS_GRP_CALL):
                assert ins.operands[0].type == X86_OP_IMM
                target = ins.operands[0].imm
                assert not start < target < end
                if ins.group(CS_GRP_JUMP):
                    assert target in boundaries
                sites.add(ins.address - self.base + ins.imm_offset)

        def reject(corrupt, expected):
            try:
                self.bind(image, corrupt)
            except ValueError as error:
                assert str(error) == expected, str(error)
            else:
                raise AssertionError(f'Accepted corruption of {self.symbol} ({expected})')

        # The object still contains unlinked call displacements.
        raw = parsed_leaf_object(obj)[0][1]['data']
        for offset in sorted(sites):
            reject(mutate_code(obj, offset, raw[offset] ^ 1), f'Changed {self.symbol} code')
        # Both routines call the allocator. Exercise an external-name edit
        # without disturbing the OMF record length or the call instruction.
        name = b'allocate_stream_buffer_'
        reject(mutate_external(obj, name, b'x' + name[1:]), f'Changed {self.symbol} call sites')
        reject(add_prefix_fixup(obj), f'Unexpected {self.symbol} fixup kind')
        cases = list(product(COUNTS, range(4), range(4)))
        for code in (image[self.raw:self.raw + self.size], body):
            for case in cases:
                exercise_copy(code[self.copy:self.copy + 22], start, *case)
        self.check_frame(image, obj)
        return len(cases), len(sites) + 3


FREAD = StreamItems('fread_', 0x60638, 458, (
    (22, 'set_errno_'), (65, 'allocate_stream_buffer_'), (238, 'read_descriptor_raw_'),
    (307, 'fill_buffer_'), (339, 'fill_buffer_'), (384, 'fill_buffer_'),
), 0x79, (0x58, 0x19f, 0x1a1))

FWRITE = StreamItems('fwrite_', 0x60944, 487, (
    (22, 'set_errno_'), (60, 'allocate_stream_buffer_'), (150, 'write_'),
    (184, 'set_errno_'), (292, 'flush_stream_'), (394, 'fputc_'), (441, 'flush_stream_'),
), 0xdf, (0x4b, 0x66, 0x75, 0x78, 0x10c, 0x10f, 0x144, 0x146, 0x15c, 0x17a, 0x1d3))
