"""Guard complete actor compiler contexts before selecting any placed ranges."""
import hashlib
import json
from pathlib import Path

LAYOUT = json.loads((Path(__file__).parent/'data/board-actor-layout.json').read_text(encoding='utf-8'))
INDEXED_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['indexed_context_file']).read_text(encoding='utf-8'))
INDEXED_PUBLIC = INDEXED_LAYOUT['context']['public']
DESTINATION_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['destination_context_file']).read_text(encoding='utf-8'))
DESTINATION_PUBLIC = DESTINATION_LAYOUT['context']['public']
VALUE_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['value_context_file']).read_text(encoding='utf-8'))
DISABLE_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['disable_context_file']).read_text(encoding='utf-8'))
CLOBBER_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['clobber_context_file']).read_text(encoding='utf-8'))
OFFSET_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['offset_context_file']).read_text(encoding='utf-8'))
EAX_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['eax_context_file']).read_text(encoding='utf-8'))
SCALAR_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['scalar_context_file']).read_text(encoding='utf-8'))
TILE_TAIL_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['tile_tail_context_file']).read_text(encoding='utf-8'))
BYTE_PAIRS_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['byte_pairs_context_file']).read_text(encoding='utf-8'))
CONSTANT_BYTES_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['constant_bytes_context_file']).read_text(encoding='utf-8'))
WORD_SEQUENCE_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['word_sequence_context_file']).read_text(encoding='utf-8'))
WORD_IMMEDIATE_LAYOUTS = json.loads((Path(__file__).parent/'data'/LAYOUT['word_immediate_contexts_file']).read_text(encoding='utf-8'))
TILE_IMMEDIATE_LAYOUTS = json.loads((Path(__file__).parent/'data'/LAYOUT['tile_immediate_contexts_file']).read_text(encoding='utf-8'))
LITERAL_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['literal_context_file']).read_text(encoding='utf-8'))
REGISTER_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['register_context_file']).read_text(encoding='utf-8'))
INDEX_LAYOUTS = json.loads((Path(__file__).parent/'data'/LAYOUT['index_contexts_file']).read_text(encoding='utf-8'))
DIRECT_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['direct_context_file']).read_text(encoding='utf-8'))
CONFIGURATION_LAYOUTS = (INDEXED_LAYOUT, DESTINATION_LAYOUT, VALUE_LAYOUT, DISABLE_LAYOUT, CLOBBER_LAYOUT, OFFSET_LAYOUT, EAX_LAYOUT, SCALAR_LAYOUT, TILE_TAIL_LAYOUT, BYTE_PAIRS_LAYOUT, CONSTANT_BYTES_LAYOUT, WORD_SEQUENCE_LAYOUT) + tuple(WORD_IMMEDIATE_LAYOUTS) + tuple(TILE_IMMEDIATE_LAYOUTS) + (LITERAL_LAYOUT, REGISTER_LAYOUT) + tuple(INDEX_LAYOUTS) + (DIRECT_LAYOUT,)
FRAGMENT_LAYOUT = json.loads((Path(__file__).parent/'data'/LAYOUT['fragment_context_file']).read_text(encoding='utf-8'))
if FRAGMENT_LAYOUT['context_file'] != LAYOUT['value_context_file']:
    raise ValueError('Fragment compiler context differs')
FRAGMENT_LAYOUT.update(context=VALUE_LAYOUT['context'], DATA=VALUE_LAYOUT['DATA'])
INPUT_LAYOUTS = json.loads((Path(__file__).parent/'data'/LAYOUT['input_fragments_file']).read_text(encoding='utf-8'))
for _inputs in INPUT_LAYOUTS:
    _owner, = (item for item in CONFIGURATION_LAYOUTS if item['context']['public'] == _inputs['public'])
    _inputs.update(context=_owner['context'], DATA=_owner['DATA'])
PLACEMENT_LAYOUTS = CONFIGURATION_LAYOUTS + (FRAGMENT_LAYOUT,) + tuple(INPUT_LAYOUTS)
CONTEXTS = {layout['context']['public']: layout['context'] for layout in CONFIGURATION_LAYOUTS}
PUBLICS = frozenset([p[2] for p in LAYOUT['publics']] + list(CONTEXTS))
GROUP_SHA256 = LAYOUT['sha256']
INDEXED_SHA256 = INDEXED_LAYOUT['context']['sha256']
DESTINATION_SHA256 = DESTINATION_LAYOUT['context']['sha256']
VALUE_SHA256 = VALUE_LAYOUT['context']['sha256']
DISABLE_SHA256 = DISABLE_LAYOUT['context']['sha256']
CLOBBER_SHA256 = CLOBBER_LAYOUT['context']['sha256']
OFFSET_SHA256 = OFFSET_LAYOUT['context']['sha256']
EAX_SHA256 = EAX_LAYOUT['context']['sha256']
SCALAR_SHA256 = SCALAR_LAYOUT['context']['sha256']
TILE_TAIL_SHA256 = TILE_TAIL_LAYOUT['context']['sha256']
BYTE_PAIRS_SHA256 = BYTE_PAIRS_LAYOUT['context']['sha256']
CONSTANT_BYTES_SHA256 = CONSTANT_BYTES_LAYOUT['context']['sha256']
WORD_SEQUENCE_SHA256 = WORD_SEQUENCE_LAYOUT['context']['sha256']
CONTEXT_DIGEST_ATTRIBUTES = dict(zip(CONTEXTS, ('INDEXED_SHA256', 'DESTINATION_SHA256', 'VALUE_SHA256', 'DISABLE_SHA256', 'CLOBBER_SHA256', 'OFFSET_SHA256', 'EAX_SHA256', 'SCALAR_SHA256', 'TILE_TAIL_SHA256', 'BYTE_PAIRS_SHA256', 'CONSTANT_BYTES_SHA256', 'WORD_SEQUENCE_SHA256')))

LITERAL_SHA256 = LITERAL_LAYOUT['context']['sha256']
CONTEXT_DIGEST_ATTRIBUTES[LITERAL_LAYOUT['context']['public']] = 'LITERAL_SHA256'

REGISTER_SHA256 = REGISTER_LAYOUT['context']['sha256']
CONTEXT_DIGEST_ATTRIBUTES[REGISTER_LAYOUT['context']['public']] = 'REGISTER_SHA256'

for _layout in INDEX_LAYOUTS:
    _attribute = 'INDEX_' + _layout['context']['object'].upper() + '_SHA256'
    globals()[_attribute] = _layout['context']['sha256']
    CONTEXT_DIGEST_ATTRIBUTES[_layout['context']['public']] = _attribute

DIRECT_SHA256 = DIRECT_LAYOUT['context']['sha256']
CONTEXT_DIGEST_ATTRIBUTES[DIRECT_LAYOUT['context']['public']] = 'DIRECT_SHA256'

# Each independently compiled initializer keeps its own complete context guard.
for _layout in WORD_IMMEDIATE_LAYOUTS:
    _public = _layout['context']['public']
    _attribute = 'WORD_IMMEDIATE_' + _layout['context']['object'].upper() + '_SHA256'
    globals()[_attribute] = _layout['context']['sha256']
    CONTEXT_DIGEST_ATTRIBUTES[_public] = _attribute


for _layout in TILE_IMMEDIATE_LAYOUTS:
    _public = _layout['context']['public']
    _attribute = 'TILE_IMMEDIATE_' + _layout['context']['object'].upper() + '_SHA256'
    globals()[_attribute] = _layout['context']['sha256']
    CONTEXT_DIGEST_ATTRIBUTES[_public] = _attribute



def structural_records(blob):
    """Keep public groups/types and complete segment/external definitions."""
    records = []; cursor = 0
    while cursor < len(blob):
        kind = blob[cursor]
        size = int.from_bytes(blob[cursor+1:cursor+3], 'little')
        end = cursor+3+size
        if size < 1 or end > len(blob):
            raise ValueError('Truncated board actor OMF record')
        if kind in (0x8c, 0x90, 0x91, 0x96, 0x98, 0x99, 0x9a):
            if sum(blob[cursor:end]) & 255:
                raise ValueError('Board actor structural OMF checksum differs')
            records.append([kind, bytes(blob[cursor+3:end-1]).hex()])
        cursor = end
    return records


def verify_context(blob, public_name=None):
    from verify_c_leaf import parsed_leaf_object
    segments, publics, names, flat, fixups = parsed_leaf_object(blob)
    if public_name is None:
        public_name = next((p[2] for p in publics if p[2] in CONTEXTS), None)
    if public_name in CONTEXTS:
        layout, digest = CONTEXTS[public_name], globals()[CONTEXT_DIGEST_ATTRIBUTES[public_name]]
    else:
        layout, digest = LAYOUT, GROUP_SHA256
    if [list(p) for p in publics] != layout['publics']:
        raise ValueError('Board actor public layout differs')
    if structural_records(blob) != layout['structure']:
        raise ValueError('Board actor structural OMF metadata differs')
    observed_segments = [[i, s['cls'], len(s['data'])]
                         for i, s in enumerate(segments) if s is not None]
    if observed_segments != layout['segments']:
        raise ValueError('Board actor segment layout differs')
    raw = bytes(segments[1]['data'])
    if digest is not None and hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('Board actor complete context digest differs')
    if any(f.target[0] == 2 and not 0 < f.target[1] < len(names) for f in fixups):
        raise ValueError('Board actor external index out of range')
    records = [[f.segment, f.offset, f.width, f.location, f.relative,
                list(f.frame), list(f.target), f.displacement,
                names[f.target[1]] if f.target[0] == 2 else None] for f in fixups]
    if sorted(flat) != layout['records']['flat_groups'] or records != layout['records']['fixups']:
        raise ValueError('Board actor complete fixup records differ')
    addends = {str(f.offset): int.from_bytes(raw[f.offset:f.offset+4], 'little') for f in fixups}
    if addends != layout['addends']:
        raise ValueError('Board actor complete fixup addends differ')
