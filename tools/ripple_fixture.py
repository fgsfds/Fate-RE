"""Load and verify the whole ripple function once per focused fixture."""
from hashlib import sha256
from pathlib import Path

from check_start_hook import DS, image
from le_fixups import read_le_fixups
import verify_c_leaf as v

BASE, RAW, SIZE = 0x2eb57, 0x54157, 855
PUBLIC = 'animate_ripple_texture_'
SOURCE = Path(__file__).resolve().parents[1] / 'src/fate/animate_ripple_texture.c'


class Ripple:
    def __init__(self, exe, build):
        assert sha256(exe).hexdigest() == v.TARGET_SHA256
        self.memory = image(exe)
        self.blob = (build / 'ripflow.obj').read_bytes()
        _, publics, externals, _, fixups = v.parsed_leaf_object(self.blob)
        assert publics == ((1, 0, PUBLIC),)
        assert len(fixups) == 39
        assert [(r.offset, externals[r.target[1]]) for r in fixups if r.relative] == [
            (44, 'random_value_'), (70, 'random_value_')]
        self.code, self.refs = v.bind_leaf_details(
            self.blob, PUBLIC, v.DATA_OFFSETS, address=BASE, functions=v.FUNCTION_ADDRESSES)
        assert self.code == exe[RAW:RAW+SIZE] and len(self.refs) == 37
        v.verify_leaf_relocations(self.code, self.refs, read_le_fixups(exe)['pointers'], BASE)
        self.loaded = self.relocate(BASE)
        assert self.loaded == self.memory[BASE:BASE+SIZE]

    def relocate(self, entry):
        loaded, _ = v.bind_leaf_details(
            self.blob, PUBLIC, {k: DS+offset for k, offset in v.DATA_OFFSETS.items()},
            address=entry, functions=v.FUNCTION_ADDRESSES)
        return loaded

    def sites(self, start, end):
        return sum(start <= BASE + offset < end for offset in self.refs)
