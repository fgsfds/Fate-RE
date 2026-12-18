"""Bind the descriptor table's self-reference using its OMF fixup."""
from bind_initialized_data import bind_initialized_data


def bind_descriptor_defaults(blob):
    payload, targets = bind_initialized_data(
        blob, '_descriptor_defaults', 88, {'_descriptor_defaults': 0x16ab4})
    if targets != {84: 0x16ab8}:
        raise ValueError('Descriptor table pointer differs')
    return payload, targets
