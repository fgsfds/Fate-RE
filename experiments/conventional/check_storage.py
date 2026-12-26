"""Verify complete initialized objects and their public addresses after linking."""
from hashlib import sha256
import json

from verify import report, require


def signature(scopes):
    return sha256(json.dumps(scopes, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def data_scopes(stage, rekit, controls, objects_by_name, expected, *, segment='_DATA'):
    objects = [stage / (name + '.obj') for name in objects_by_name]
    if controls:
        objects.extend(controls / (name + '.obj') for name in objects_by_name)
    inputs = report(rekit, 'omf-layouts', *objects, '--segment', segment)['inputs']
    scopes = []
    for obj in inputs:
        module, = obj['modules']
        scopes.append(module['scope'])
    count = len(objects_by_name)
    require(len(scopes) == len(objects) and signature(scopes[:count]) == expected and
            (not controls or scopes[:count] == scopes[count:]), 'Changed initialized DATA, symbols or fixups')
    return scopes[:count]


def check_data(stage, rekit, image, scopes, demo, objects_by_name):
    objects = [stage / (name + '.obj') for name in objects_by_name]
    options = [] if demo else ['--wlink-map', image.with_suffix('.map'), '--require-all-members',
                               '--require-clean-map']
    proof = report(rekit, 'omf-candidates', image, *objects, '--data', '--object', '2', *options)
    if not demo:
        proof_map = proof['wlink_map']
        require(proof_map['supported_placements'] == len(objects_by_name) and
                proof_map['public_names'] == sum(len(s['symbols']) for s in scopes),
                'Missing initialized DATA or public symbols')
    addresses = {}
    for name, scope, obj in zip(objects_by_name, scopes, proof['inputs'], strict=True):
        match, = obj['matches']
        position, = match['placements']
        size, native, original = objects_by_name[name]
        base = original if demo else native
        require(match['segment']['size'] == size and position['offset'] == base and
                not position['bindings'] and (demo or position['wlink']['supported']),
                f'{name} has unexpected storage')
        for public in scope['symbols']:
            require(public['name'] not in addresses, 'Repeated DATA public')
            addresses[public['name']] = base + public['offset']
    return addresses
