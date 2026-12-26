"""Produce both ownership inventories and a small summary from one full checkpoint."""
import argparse
import json
from pathlib import Path

from code_attribution import assembly_bytes, assembly_plan, default_library_counts
from compare_exe import TARGET_SHA256
from component_inventory import CODE, CODE_END, inventory
from restoration_build import digest, write_json
from restoration_coverage import AUDIT, ROOT, historical_assembly, initialized_bytes, restored_c_bytes
from restoration_diagram import scope_bytes, linked_sites, DEMO_CODE_SITES
from validation_workflow import validation_inputs


def breakdown(counts, precompiled=0):
    standalone = counts['standalone assembly'] + counts.get('assembly table or alignment', 0)
    inline = counts['inline assembly']
    total = CODE_END - CODE
    if (counts['compiler instructions'] + counts['compiler table or alignment']
            + standalone + inline != total or any(n < 0 for n in counts.values())):
        raise ValueError('Incomplete CODE attribution')
    parts = dict(compiler=counts['compiler instructions'], tables=counts['compiler table or alignment'])
    parts.update(assembly_bytes(standalone, inline, precompiled))
    return {name: dict(bytes=n, percent=round(n * 100 / total, 3)) for name, n in parts.items()}


def check_profile(profile, historical):
    """Check reported C, assembly and library shares against actual byte ownership."""
    standalone, inline = AUDIT['standalone_assembly'], AUDIT['inline_assembly']
    if historical:
        expected = historical_assembly(standalone, inline)
    else:
        selected, _ = default_library_counts(ROOT / 'tools/data')
        expected = assembly_bytes(standalone, inline, sum(n for _, n in selected))
    expected['compiler'] = restored_c_bytes(AUDIT['code_bytes'], expected, AUDIT['unattributed'])
    expected['tables'] = AUDIT['compiler_tables_and_alignment']
    if any(profile[key]['bytes'] != count for key, count in expected.items()):
        label = 'historical' if historical else 'bundled'
        raise ValueError(f'Check {label} C, assembly and library counts in the attribution audit')


def checkpoint(build, markers):
    receipt = json.loads((build / 'validation.json').read_bytes())
    if (receipt.get('mode') != 'full' or receipt.get('status') != 'passed'
            or not receipt.get('whole_image_verified') or not receipt.get('reference_compared')
            or receipt.get('executable_sha256') != TARGET_SHA256
            or receipt.get('validation_inputs') != validation_inputs()):
        raise ValueError('Expected current full validation with independent reference')
    artifacts = receipt['artifact_hashes']
    if (artifacts.get('FATE.EXE') != TARGET_SHA256
            or any(digest(build / path) != expected for path, expected in artifacts.items())):
        raise ValueError('Changed checkpoint artifacts')
    if json.loads(markers.read_bytes())['totals']['unknown_bytes']:
        raise ValueError('Resolve unknown marker bytes first')
    compiled, linked = scope_bytes()
    stored = json.loads((build / 'initialized.json').read_bytes())
    fonts = json.loads((build / 'fonts.json').read_bytes())
    if stored['target_sha256'] != TARGET_SHA256 or fonts['target_sha256'] != TARGET_SHA256:
        raise ValueError('Initialized DATA target differs')
    c_data, asm_data = initialized_bytes(stored)
    summary = dict(sha256=TARGET_SHA256, fixtures=len(receipt['fixtures']),
                   initialized_data=dict(c_objects=c_data, assembled=asm_data,
                                         precompiled_fonts=fonts['dependency_data_bytes']),
                   smoke=receipt['game_smoke'], wmake_bytes=compiled, wlink_bytes=linked,
                   linked_sites=linked_sites(), code_sites=DEMO_CODE_SITES, profiles={})
    for name, old in [('bundled', False), ('historical', True)]:
        if old and 'wat100a/FATE.EXE' not in artifacts:
            continue
        data = inventory(build, markers, watcom100a=old)
        summary['profiles'][name] = breakdown(data['implementation']['CODE'],
                                              sum(data['selected_library_code'].values()))
        plan = assembly_plan(data['spans'])
        profile = summary['profiles'][name]
        check_profile(profile, old)
        if (sum(plan.values()) != profile['combined']['bytes']
                or not old and plan['keep'] != AUDIT['preserved_assembly']):
            raise ValueError('Assembly plan differs from the measured ownership inventory')
        for key, count in plan.items():
            profile[key] = dict(bytes=count, percent=round(count * 100 / (CODE_END - CODE), 3))
        write_json(build / (name + '-ownership.json'), data)
    write_json(build / 'checkpoint.json', summary)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('markers', type=Path)
    args = parser.parse_args()
    print(json.dumps(checkpoint(args.build.resolve(), args.markers), indent=2))
