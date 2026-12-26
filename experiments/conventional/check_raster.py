"""Check the renderer's self-modifying A.ASM against its callers and optional period object."""
from hashlib import sha256
from struct import pack_into

from check_unit import control_code
from verify import report, require
from verify_c_leaf import DATA_OFFSETS, FUNCTION_ADDRESSES


RASTER = {'raster': (5055, 41, 367, 0, 0x73ff0)}
CONTROL = '1d314188581fd026f2f451e5fe85b0ab01aa5d8fa59b20dd9a3b7a64d2d72b48'
# The compiler objects do not import these three assembly scratch words.
SCRATCH = {'_asm4': 0x286ab0, '_ebpbak': 0x286b3c, '_espbak': 0x286b2c}


def check_raster(scope, positions, bound, demo):
    """Check all operand addresses in each LE image and the call sites in WLINK."""
    size, count, fields, _, start = RASTER['raster']
    base = positions['raster'] - 0x10000
    require(base % 16 == 0 and scope['segment']['attributes'] == 0x69, 'Raster paragraph alignment')
    public = {p['name']: p['offset'] for p in scope['symbols']}
    addresses = dict(FUNCTION_ADDRESSES, slopevlin2_=0x74ec0)
    require(len(public) == count and all(addresses[k] == start + v for k, v in public.items()),
            'Raster entry points moved')
    data = {**DATA_OFFSETS, **SCRATCH}
    imports = set()
    local = 0
    for ref in bound['raster']:
        target = ref['target']
        if 'segment' in target:
            require(target['segment'] == scope['segment']['segment'] and 0 <= ref['addend'] < size and
                    ref['object'] == 1 and ref['offset'] == base + ref['addend'], 'Raster self-reference')
            local += 1
        else:
            name = target['external']
            require(ref['object'] == 2 and (not demo or ref['inferred_base'] == data[name]),
                    f'Raster data provider {name}')
            imports.add(name)
    require((local, len(imports), len(bound['raster'])) == (277, 15, fields), 'Raster binding counts')
    if demo:
        return
    calls = []
    for refs in bound.values():
        for ref in refs:
            name = ref['target'].get('external')
            if name in public:
                require(ref['relative'] and ref['object'] == 1 and ref['addend'] == 0 and
                        ref['offset'] == base + public[name], f'Wrong raster entry {name}')
                calls.append(name)
    unused = {'setupslopevlin2_', 'slopevlin2_'}
    require(len(calls) == 130 and calls.count('setvlinebpl_') == 3
            and public.keys() - set(calls) == unused, 'Renderer raster callers')


def normalized(code, scope, *, historical):
    """Resolve local rel32s. Compare every other field by location, symbol and addend."""
    data = bytearray(code)
    operands = []
    branches = 0
    # Forward references can be emitted after higher-address FIXUPP entries.
    # Compare by site, rejecting duplicate or overlapping four-byte fields.
    end = 0
    for field in sorted(scope['fields'], key=lambda f: f['site']):
        pos, value = field['site'], field['addend']
        target = field['target']
        frame = target if historical else {'group': 1, 'name': 'FLAT'}
        require(field['width'] == 4 and field['location'] == 9 and field['frame'] == frame
                and end <= pos <= len(code) - 4, 'Raster field encoding')
        end = pos + 4
        if 'segment' in target:
            require(target == field['section'] and 0 <= value < len(code), 'Nonlocal raster target')
            symbol = None
        else:
            symbol = target['external'].lower()
        if field['relative']:
            require(historical and symbol is None, 'Unexpected raster branch relocation')
            pack_into('<i', data, pos, value - pos - 4)
            branches += 1
        else:
            operands.append((pos, symbol, value))
            pack_into('<I', data, pos, 0)
    require(branches == (32 if historical else 0) and len(operands) == 367, 'Raster fixup count')
    symbols = sorted((p['offset'], p['name'].lower()) for p in scope['symbols'])
    return data, symbols, operands


def compare_original(rekit, obj, control):
    """Read the optional A.OBJ only after the native binary has been linked."""
    require(sha256(control.read_bytes()).hexdigest() == CONTROL, 'Unrecognized A.OBJ')
    old, new = report(rekit, 'omf-layouts', control, obj, '--segment', 'CODE')['inputs']
    require(normalized(*control_code(control, old), historical=True) ==
            normalized(*control_code(obj, new), historical=False), 'A.OBJ instructions, names or fields differ')
