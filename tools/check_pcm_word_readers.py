"""Check signed, unsigned and swapped PCM word loads at unaligned addresses."""

import argparse
import json
from pathlib import Path
from struct import pack, unpack

from check_drawsprite_entry import STACK
from check_start_hook import DS, image
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EDI, UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP


SOURCE_END, MIX_END = DS + 0x16c20, DS + 0x16c10
DESTINATION, RETURN = STACK + 0x100, STACK + 0x200
CASES = (
    # Entry, on-disk frames, expected per-frame deltas, output capacity.
    (0x6c1fa, ((0xff85,), (350,), (0x8000,)), ((-123,), (350,), (-32768,)), 4),
    (0x6c3c4, ((0x8000, 0x7fff), (93, 0xffb4)), ((-32768, 32767), (93, -76)), 1),
    (0x6d164, ((600, 0xfdd5), (0xfff0, 235)), ((-555, 600), (235, -16)), 2),
    (0x6d18d, ((0, 0xffff), (0x8000, 0x7ffe)), ((32767, -32768), (-2, 0)), 3),
    (0x6c3c4, ((10, 20),), (), 1),
)
MUTATIONS = (
    (0x6c3d2, 2, 0, 1),  # Read the left channel twice.
    (0x6d172, 2, 0, 2),  # Read the first word for both swapped channels.
)


def check(memory, index):
    entry, frames, deltas, capacity = CASES[index]
    channels = len(frames[0])
    source = STACK + 0x81 + 2 * (index % 2)
    source_frames = len(frames) if deltas else 0
    mixed = min(source_frames, capacity)
    frame_bytes = 4 * channels
    initial = tuple(0x7ffffff1 + 57 * i for i in range((capacity + 1) * channels))
    expected = list(initial)
    for frame, delta in enumerate(deltas[:mixed]):
        for channel, sample in enumerate(delta):
            slot = frame * channels + channel
            expected[slot] = (expected[slot] + sample) & 0xffffffff

    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(0, len(memory))
    cpu.mem_write(0, memory)
    cpu.mem_write(source, b"".join(pack(f"<{channels}H", *frame) for frame in frames))
    cpu.mem_write(DESTINATION, pack(f"<{len(initial)}I", *initial))
    cpu.mem_write(SOURCE_END, pack("<I", source + 2 * channels * source_frames))
    cpu.mem_write(MIX_END, pack("<I", DESTINATION + frame_bytes * (capacity - 1)))
    cpu.mem_write(STACK, pack("<I", RETURN))
    cpu.reg_write(UC_X86_REG_ESI, source)
    cpu.reg_write(UC_X86_REG_EDI, DESTINATION)
    cpu.reg_write(UC_X86_REG_ESP, STACK)
    cpu.emu_start(entry, RETURN, count=120)
    assert cpu.reg_read(UC_X86_REG_EIP) == RETURN
    assert cpu.reg_read(UC_X86_REG_ESP) == STACK + 4
    assert cpu.reg_read(UC_X86_REG_ESI) == source + 2 * channels * mixed
    assert cpu.reg_read(UC_X86_REG_EDI) == DESTINATION + frame_bytes * mixed
    actual = list(unpack(f"<{len(initial)}I", cpu.mem_read(DESTINATION, 4 * len(initial))))
    return actual == expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    memory = image(args.exe.read_bytes())
    for index in range(len(CASES)):
        assert check(memory, index), f"PCM accumulator mismatch in case {index}"
    for address, old, new, index in MUTATIONS:
        assert memory[address] == old
        changed = memory[:address] + bytes([new]) + memory[address + 1:]
        assert not check(changed, index), f"case {index} accepted a wrong channel offset"
    args.output.write_text(json.dumps({"cases": len(CASES), "mutations_rejected": len(MUTATIONS)}) + "\n")
    print(f"PASS: {len(CASES)} PCM word-reader cases and {len(MUTATIONS)} mutation controls")


if __name__ == "__main__":
    main()
