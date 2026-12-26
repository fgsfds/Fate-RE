"""Generate/check the coverage overview from independent checked-in inventories."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from build_watcom100a import MODULES as WATCOM100A_MODULES
from code_attribution import assembly_bytes, default_library_counts
from compare_exe import TARGET_SHA256
from restoration_diagram import progress_table, trial_details

ROOT = Path(__file__).resolve().parents[1]
START = '<!-- restoration-coverage:start -->'
END = '<!-- restoration-coverage:end -->'
ATTR_START = '<!-- code-attribution:start -->'
ATTR_END = '<!-- code-attribution:end -->'
def text_sha_matches(data, expected):
    """Verify text content across Git's LF and CRLF checkout conversions."""
    lf = data.replace(b'\r\n', b'\n')
    return any(sha256(value).hexdigest() == expected
               for value in (data, lf, lf.replace(b'\n', b'\r\n')))


def check_standalone_revision(transfer, source, changes):
    """Join an earlier assembly replacement to its first inline reduction."""
    if text_sha_matches(source, transfer['source_sha256']):
        return
    if not changes:
        raise ValueError('Invalid standalone transfer evidence')
    first = changes[0]
    # A source may supply multiple units built with different switches.
    # Use the baseline for the object named by the follow-up measurement.
    baseline = transfer
    if 'objects' in transfer:
        baseline = transfer['objects'].get(first.get('object'), {})
    if (first.get('before_source_sha256') != transfer['source_sha256']
            or first.get('target_sha256') != transfer['target_sha256']
            or not baseline.get('marker_object_sha256')
            or first.get('baseline_marker_sha256') != baseline['marker_object_sha256']):
        raise ValueError('Invalid standalone transfer baseline')

    # Changes in another public of the same source need not repeat this one.
    # For shared publics, reconstruct the entire old inline set at its origin.
    previous = {row['symbol']: row for row in transfer.get('transfers', [transfer])}
    for public in first.get('publics', []):
        row = previous.get(public['symbol'])
        if row is None:
            continue
        start, size = public['offset'], public['bytes']
        old = {i for a, b in row['inline_offsets'] for i in range(a, b)}
        kept = {i for a, b in public['inline_offsets'] for i in range(a, b)}
        removed = {i - start for a, b in first['transferred_ranges']
                   for i in range(max(a, start), min(b, start + size))}
        if (row.get('object', first.get('object')) != first.get('object')
                or row['raw_offset'] != public['raw_offset'] or size != row['bytes']
                or row['inline_bytes'] != public['previous_inline']
                or kept & removed or kept | removed != old):
            raise ValueError('Standalone transfer inline ranges differ')


def check_header_revision(prior, update):
    """Advance a dependency hash without counting unchanged code as progress."""
    old = prior.get('source_headers', {})
    new = update.get('source_headers', {})
    if (not old or old.keys() != new.keys() or new == old
            or old != update.get('before_source_headers')
            or update.get('object') != prior.get('object')
            or update.get('target_sha256') != TARGET_SHA256
            or update.get('before_source_sha256') != prior.get('source_sha256')
            or update.get('source_sha256') != prior.get('source_sha256')
            or update.get('baseline_marker_sha256') != prior.get('marker_object_sha256')
            or update.get('baseline_ordinary_sha256') != prior.get('ordinary_object_sha256')
            or 'transferred_ranges' in update or 'transferred' in update
            or update.get('measured_publics', 0) <= 0 or update.get('measured_bytes', 0) <= 0
            or any(update.get(k) not in ('identical', 'dependency-times')
                   for k in ('marker_comparison', 'ordinary_comparison'))):
        raise ValueError('Invalid shared header revision')


def check_source_revision(prior, update):
    """Keep inline counts fixed when a source also joins a conventional module."""
    if (update.get('target_sha256') != TARGET_SHA256
            or update.get('object') != prior.get('object')
            or update.get('before_source_sha256') != prior.get('source_sha256')
            or not update.get('source_sha256') or update['source_sha256'] == prior['source_sha256']
            or update.get('source_headers', {}) != prior.get('source_headers', {})
            or 'transferred_ranges' in update or 'transferred' in update
            or update.get('measured_publics', 0) <= 0 or update.get('measured_bytes', 0) <= 0):
        raise ValueError('Invalid source revision')
    for kind in ('ordinary', 'marker'):
        if (update.get(f'prior_{kind}_sha256') != prior.get(f'{kind}_object_sha256')
                or not update.get(f'{kind}_object_sha256')
                or not update.get(f'baseline_{kind}_sha256')
                or not update.get(f'{kind}_content_sha256')
                or update.get(f'{kind}_content_sha256') != update.get(f'baseline_{kind}_content_sha256')):
            raise ValueError(f'Changed {kind} content in source revision')


def check_absorbed_slices(previous, owners):
    """A whole routine can retire a measured slice without losing its C bytes."""
    if previous.keys() != owners.keys():
        raise ValueError('Standalone transfer is absent from the C inventory')
    for name, row in previous.items():
        owner = owners[name]
        offset = row['raw_offset'] - owner['raw_offset']
        if offset < 0 or offset + row['bytes'] > owner['bytes']:
            raise ValueError('Retired slice outside replacement')
        old = {offset + i for a, b in row['inline_offsets'] for i in range(a, b)}
        new = {i for a, b in owner['inline_offsets'] for i in range(a, b)}
        if (new & set(range(offset, offset + row['bytes']))) - old:
            raise ValueError('Retired compiler bytes became inline')


def check_retired_transfer(source, transfer, owners):
    """Keep historical slice evidence after merging a helper into one complete public."""
    rows = transfer.get('transfers', [transfer])
    owner = owners.get(rows[0]['symbol'])
    if (not owner or not transfer.get('source_sha256')
            or owner.get('retired_sources', {}).get(source) != transfer['source_sha256']
            or any(owners.get(row['symbol']) is not owner for row in rows)
            or owner.get('compiler_slice') != [0, owner['bytes']]
            or owner.get('compiler_public_bytes') != owner['bytes']):
        raise ValueError('Retired source lacks a complete measured replacement')


def public_sites(ranges, size):
    result = set()
    end = 0
    for a, b in ranges:
        if not end <= a < b <= size:
            raise ValueError('Consolidated inline range outside public or overlapping')
        result.update(range(a, b))
        end = b
    return result


def check_standalone_inline(transfer, rows):
    """Only previously standalone bytes may become new inline instructions."""
    total = gain = removed = 0
    for row in rows:
        size = row['bytes']
        standalone = public_sites(row.get('previous_standalone_ranges', ()), size)
        before = public_sites(row.get('previous_inline_ranges', ()), size)
        after = public_sites(row['inline_offsets'], size)
        moved = public_sites(row.get('standalone_to_inline_ranges', ()), size)
        recovered = public_sites(row.get('transferred_ranges', ()), size)
        if (standalone & before or not moved <= standalone or not recovered <= before
                or after != (before - recovered) | moved or len(after) != row['inline_bytes']):
            raise ValueError('Changed standalone and inline byte ownership')
        total += len(standalone)
        removed += len(recovered)
        gain += len(standalone - moved) + len(recovered)
    if (total != transfer['previous_standalone_bytes'] or gain != transfer['net_compiler_bytes']
            or transfer.get('previous_inline_transferred', 0) != removed):
        raise ValueError('Incorrect standalone transfer totals')


def check_consolidated_public(changes, row):
    """Keep a retired one-public C unit's measurement chain attached to its new owner."""
    prior = next((item for item in reversed(changes) if item.get('kind') != 'header_revision'), {})
    old = row['consolidates']
    expected = (old['symbol'], row['raw_offset'], row['bytes'])
    publics = prior.get('publics', [])
    if (prior.get('target_sha256') != TARGET_SHA256
            or prior.get('source_sha256') != old['source_sha256']
            or prior.get('object') != old['object']
            or prior.get('bytes') != row['bytes'] or len(publics) != 1
            or (publics[0]['symbol'], publics[0]['raw_offset'], publics[0]['bytes']) != expected
            or publics[0]['offset'] != 0):
        raise ValueError('Consolidated C public differs from its recorded measurement')

    # Account for the exact sites moving in both directions. A return to
    # the original hardware macros requires full public evidence in the
    # historical engine. Equal totals could conceal unrelated changes.
    def sites(ranges):
        return public_sites(ranges, row['bytes'])

    before = sites(prior.get('inline_offsets', ()))
    current = sites(row.get('inline_offsets', ()))
    gained = sites(row.get('transferred_ranges', ()))
    restored = sites(row.get('restored_inline_ranges', ()))
    if restored:
        from build_inline_evidence import column_inline_sites
        proven = column_inline_sites(row.get('historical_function'), row['raw_offset'], row['bytes'])
        if current != proven:
            raise ValueError('Consolidated helpers differ from historical engine')
    if (len(before) != prior['inline_bytes'] or len(current) != row['inline_bytes']
            or before != sites(publics[0].get('inline_offsets', ()))
            or len(before) != publics[0].get('inline_bytes', 0)
            or before - current != gained or current - before != restored):
        raise ValueError('Consolidated inline sites differ from prior measurement')


def revised_inputs(source, transfer, revision):
    """Advance source pins only for an unchanged set of measured ordinary and marker objects."""
    inputs = {source: transfer['source_sha256'], **transfer.get('source_headers', {})}
    updated = revision.get('inputs', {})
    objects = transfer.get('objects', {})
    if (revision.get('target_sha256') != TARGET_SHA256
            or revision.get('before_inputs') != inputs or inputs.keys() != updated.keys()
            or updated == inputs or not objects or revision.get('objects') != sorted(objects)
            or revision.get('measured_publics', 0) <= 0 or revision.get('measured_bytes', 0) <= 0):
        raise ValueError('Invalid standalone input revision')
    for kind in ('ordinary', 'marker'):
        baseline = revision.get('baseline_' + kind + '_content_sha256')
        if (not baseline or len(baseline) != 64 or baseline != revision.get(kind + '_content_sha256')):
            raise ValueError('Changed object content in standalone input revision')
    return dict(transfer, source_sha256=updated[source],
                source_headers={k: updated[k] for k in inputs if k != source})


def read_attribution_audit():
    audit = json.loads((ROOT / 'tools/data/watcom-attribution-audit.json').read_text(encoding='utf-8'))
    inventory = json.loads((ROOT / 'tools/data/matching-routines.json').read_bytes())
    spans = {(row['symbol'], int(row['raw_offset'], 16), row['bytes'])
             for row in inventory['spans']}
    replacements = []
    previous, owners, consolidated = {}, {}, {}
    for entry in audit.get('standalone_transfers', []):
        evidence = (ROOT / entry['evidence']).read_bytes()
        if not text_sha_matches(evidence, entry['sha256']):
            raise ValueError('Standalone transfer evidence digest differs')
        transfer = json.loads(evidence)
        for change in entry.get('input_revisions', []):
            revision = (ROOT / change['evidence']).read_bytes()
            if not text_sha_matches(revision, change['sha256']):
                raise ValueError('Standalone input revision digest differs')
            transfer = revised_inputs(entry['source'], transfer, json.loads(revision))
        if (transfer['target_sha256'] != TARGET_SHA256
                or any(not text_sha_matches((ROOT / path).read_bytes(), pin)
                       for path, pin in transfer.get('source_headers', {}).items())):
            raise ValueError('Invalid standalone transfer evidence')
        replacements.append((entry['source'], transfer))
        rows = transfer.get('transfers', [transfer])
        if not rows:
            raise ValueError('Empty standalone transfer evidence')
        if any('standalone_to_inline_ranges' in row or 'previous_standalone_ranges' in row for row in rows):
            check_standalone_inline(transfer, rows)
        for row in rows:
            if (row['compiler_bytes'] + row['inline_bytes'] != row['bytes']
                    or sum(b-a for a, b in row['inline_offsets']) != row['inline_bytes']):
                raise ValueError('Invalid standalone transfer evidence')
            if (row['symbol'], row['raw_offset'], row['bytes']) not in spans:
                if row['symbol'] in previous or row.get('absorbs'):
                    raise ValueError('Ambiguous retired slice')
                previous[row['symbol']] = row
            if 'consolidates' in row:
                source = row['consolidates']['source']
                if source in consolidated or row['symbol'] in previous or (ROOT / source).exists():
                    raise ValueError('Ambiguous consolidated C public')
                consolidated[source] = row
            for name in row.get('absorbs', []):
                if name in owners:
                    raise ValueError('Duplicate replacement for retired slice')
                owners[name] = row
    check_absorbed_slices(previous, owners)
    source_heads = {}
    header_heads = {}
    source_transfers = {}
    for entry in audit.get('additional_transfers', []):
        evidence = (ROOT / entry['evidence']).read_bytes()
        if not text_sha_matches(evidence, entry['sha256']):
            raise ValueError('Additional transfer evidence digest differs')
        transfer = json.loads(evidence)
        if transfer.get('kind') in ('header_revision', 'source_revision'):
            source = entry['source']
            if not source_transfers.get(source):
                raise ValueError('Missing baseline for measured revision')
            check = check_source_revision if transfer['kind'] == 'source_revision' else check_header_revision
            check(source_transfers[source][-1], transfer)
            source_transfers[source].append(transfer)
            source_heads[source] = transfer['source_sha256']
            header_heads[source] = transfer.get('source_headers', {})
            continue
        ranges = transfer.get('transferred_ranges', [transfer.get('transferred')])
        if (not ranges or any(not 0 <= a < b <= transfer['bytes'] for a, b in ranges)
                or any(b > c for (_, b), (c, _) in zip(ranges, ranges[1:]))
                or transfer['previous_inline'] - sum(b-a for a, b in ranges) != transfer['inline_bytes']
                or sum(b - a for a, b in transfer['inline_offsets']) != transfer['inline_bytes']
                or transfer.get('before_source_headers', {}) != header_heads.get(entry['source'], {})
                or (entry['source'] in source_heads and transfer['before_source_sha256']
                    != source_heads[entry['source']])):
            raise ValueError('Invalid additional transfer evidence')
        source_transfers.setdefault(entry['source'], []).append(transfer)
        source_heads[entry['source']] = transfer['source_sha256']
        header_heads[entry['source']] = transfer.get('source_headers', {})
    for source, transfer in replacements:
        if (ROOT / source).is_file():
            check_standalone_revision(transfer, (ROOT / source).read_bytes(), source_transfers.get(source))
        else:
            # The evidence file and each retired range were checked above.
            # Publics with later revisions still require their full chain below.
            check_retired_transfer(source, transfer, owners)
    if consolidated.keys() - source_heads.keys():
        raise ValueError('Missing history for consolidated C public')
    for source, digest in source_heads.items():
        if source in consolidated:
            check_consolidated_public(source_transfers[source], consolidated[source])
        elif not text_sha_matches((ROOT / source).read_bytes(), digest):
            raise ValueError('Additional transfer source digest differs')
        for header, pin in header_heads[source].items():
            if not text_sha_matches((ROOT / header).read_bytes(), pin):
                raise ValueError(f'Additional transfer header digest differs for {header}')
    if 'dac_transfer_sha256' in audit:
        evidence = (ROOT / 'tools/data/watcom-dac-transfer.json').read_bytes()
        if not text_sha_matches(evidence, audit['dac_transfer_sha256']):
            raise ValueError('DAC transfer evidence digest differs')
        transfer = json.loads(evidence)
        start, end = transfer['transferred']
        if (not 0 <= start < end <= transfer['bytes']
                or transfer['previous_inline'] - (end - start) != transfer['inline_bytes']
                or sum(b - a for a, b in transfer['inline_offsets']) != transfer['inline_bytes']):
            raise ValueError('Invalid DAC transfer evidence')
    if 'text_attribute_transfer_sha256' in audit:
        evidence = (ROOT / 'tools/data/watcom-text-attribute-transfer.json').read_bytes()
        if not text_sha_matches(evidence, audit['text_attribute_transfer_sha256']):
            raise ValueError('Text attribute evidence digest differs')
        transfer = json.loads(evidence)
        previous = json.loads((ROOT / 'tools/data/watcom-dac-transfer.json').read_bytes())
        start, end = transfer['transferred']
        if (not 0 <= start < end <= transfer['bytes']
                or transfer['previous_inline'] - (end - start) != transfer['inline_bytes']
                or sum(b - a for a, b in transfer['inline_offsets']) != transfer['inline_bytes']
                or transfer['before_source_sha256'] != previous['source_sha256']
                or ('text_service_transfer_sha256' not in audit
                    and not text_sha_matches((ROOT / 'src/runtime/set_video_mode.c').read_bytes(), transfer['source_sha256']))):
            raise ValueError('Invalid text attribute transfer evidence')
    if 'text_service_transfer_sha256' in audit:
        evidence = (ROOT / 'tools/data/watcom-text-service-transfer.json').read_bytes()
        if not text_sha_matches(evidence, audit['text_service_transfer_sha256']):
            raise ValueError('Text service evidence digest differs')
        transfer = json.loads(evidence)
        previous = json.loads((ROOT / 'tools/data/watcom-text-attribute-transfer.json').read_bytes())
        start, end = transfer['transferred']
        if (not 0 <= start < end <= transfer['bytes']
                or transfer['previous_inline'] - (end - start) != transfer['inline_bytes']
                or sum(b - a for a, b in transfer['inline_offsets']) != transfer['inline_bytes']
                or transfer['before_source_sha256'] != previous['source_sha256']
                or ('text_or_transfer_sha256' not in audit
                    and not text_sha_matches((ROOT / 'src/runtime/set_video_mode.c').read_bytes(), transfer['source_sha256']))):
            raise ValueError('Invalid text service transfer evidence')
    if 'text_or_transfer_sha256' in audit:
        evidence = (ROOT / 'tools/data/watcom-text-or-transfer.json').read_bytes()
        if not text_sha_matches(evidence, audit['text_or_transfer_sha256']):
            raise ValueError('Text attribute OR evidence digest differs')
        transfer = json.loads(evidence)
        previous = json.loads((ROOT / 'tools/data/watcom-text-service-transfer.json').read_bytes())
        start, end = transfer['transferred']
        if (not 0 <= start < end <= transfer['bytes']
                or transfer['previous_inline'] - (end - start) != transfer['inline_bytes']
                or sum(b - a for a, b in transfer['inline_offsets']) != transfer['inline_bytes']
                or transfer['before_source_sha256'] != previous['source_sha256']
                or ('text_start_transfer_sha256' not in audit
                    and not text_sha_matches((ROOT / 'src/runtime/set_video_mode.c').read_bytes(), transfer['source_sha256']))):
            raise ValueError('Invalid text attribute OR transfer evidence')
    if 'text_start_transfer_sha256' in audit:
        evidence = (ROOT / 'tools/data/watcom-text-start-transfer.json').read_bytes()
        if not text_sha_matches(evidence, audit['text_start_transfer_sha256']):
            raise ValueError('Text initialization evidence digest differs')
        transfer = json.loads(evidence)
        previous = json.loads((ROOT / 'tools/data/watcom-text-or-transfer.json').read_bytes())
        start, end = transfer['transferred']
        old_ranges = previous['inline_offsets']
        expected = []
        for lo, hi in old_ranges:
            if hi <= start or lo >= end:
                expected.append([lo, hi])
            else:
                if lo < start:
                    expected.append([lo, start])
                if end < hi:
                    expected.append([end, hi])
        if (transfer['symbol'] != previous['symbol'] or transfer['bytes'] != previous['bytes']
                or not any(lo <= start < end <= hi for lo, hi in old_ranges)
                or transfer['previous_inline'] != previous['inline_bytes']
                or transfer['inline_bytes'] != transfer['previous_inline'] - (end - start)
                or transfer['inline_offsets'] != expected
                or transfer['before_source_sha256'] != previous['source_sha256']
                or ('text_shift_transfer_sha256' not in audit
                    and not text_sha_matches((ROOT / 'src/runtime/set_video_mode.c').read_bytes(), transfer['source_sha256']))):
            raise ValueError('Invalid text initialization transfer evidence')
    if 'text_shift_transfer_sha256' in audit:
        evidence = (ROOT / 'tools/data/watcom-text-shift-transfer.json').read_bytes()
        if not text_sha_matches(evidence, audit['text_shift_transfer_sha256']):
            raise ValueError('Text shift evidence digest differs')
        transfer = json.loads(evidence)
        previous = json.loads((ROOT / 'tools/data/watcom-text-start-transfer.json').read_bytes())
        shared = transfer['shared_mode_map']
        start, end = transfer['transferred']
        expected = []
        for lo, hi in previous['inline_offsets']:
            if hi <= start or lo >= end:
                expected.append([lo, hi])
            else:
                if lo < start:
                    expected.append([lo, start])
                if end < hi:
                    expected.append([end, hi])
        if (transfer['symbol'] != previous['symbol'] or transfer['bytes'] != previous['bytes']
                or not any(lo <= start < end <= hi for lo, hi in previous['inline_offsets'])
                or transfer['previous_inline'] != previous['inline_bytes']
                or transfer['inline_bytes'] != transfer['previous_inline'] - (end - start)
                or transfer['inline_offsets'] != expected
                or transfer['before_source_sha256'] != previous['source_sha256']
                or shared['before_source_sha256'] != transfer['source_sha256']
                or not text_sha_matches((ROOT / 'src/runtime/set_video_mode.c').read_bytes(), shared['source_sha256'])
                or not text_sha_matches((ROOT / 'src/runtime/gfxmode.h').read_bytes(), shared['header_sha256'])):
            raise ValueError('Invalid text shift transfer evidence')
    if 'render_native_evidence_sha256' in audit:
        evidence = (ROOT / 'tools/data/render-native-attribution.json').read_bytes()
        if not text_sha_matches(evidence, audit['render_native_evidence_sha256']):
            raise ValueError('Rendering evidence digest differs')
        transfer = json.loads(evidence)
        if transfer['target_sha256'] != TARGET_SHA256:
            raise ValueError('Rendering evidence target differs')
        for symbol, public in transfer['publics'].items():
            # Source files are stored with LF endings in Git.
            source = (ROOT / public['source']).read_bytes().replace(b'\r\n', b'\n')
            if sha256(source).hexdigest() != public['source_sha256']:
                changes = source_transfers.get(public['source'], [])
                if not changes or changes[0]['before_source_sha256'] != public['source_sha256']:
                    raise ValueError('Rendering source evidence differs')
                ranges = [tuple(pair) for pair in public['inline_ranges']]
                for change in changes:
                    if change['symbol'] != symbol:
                        raise ValueError('Rendering transfer symbol differs')
                    for lo, hi in change.get('transferred_ranges', [change.get('transferred')]):
                        if not any(a <= lo < hi <= b for a, b in ranges):
                            raise ValueError('Rendering transfer exceeds original inline ranges')
                        ranges = [(x, y) for a, b in ranges
                                  for x, y in ((a, min(b, lo)), (max(a, hi), b)) if x < y]
        for row in transfer['spans']:
            lo, hi = row['start'], row['end']
            if (hi - lo != row['bytes'] or any(a < hi and lo < b
                    for a, b in transfer['publics'][row['public']]['inline_ranges'])):
                raise ValueError('Rendering transfer overlaps inline assembly')
    if 'presentation_extent_evidence_sha256' in audit:
        evidence = (ROOT / 'tools/data/presentation-extent-attribution.json').read_bytes()
        if not text_sha_matches(evidence, audit['presentation_extent_evidence_sha256']):
            raise ValueError('Presentation extent evidence digest differs')
        transfer = json.loads(evidence)
        source = (ROOT / transfer['source']).read_bytes()
        if (transfer['target_sha256'] != TARGET_SHA256 or transfer['inline_bytes'] != 0
                or not text_sha_matches(source, transfer['source_sha256'])
                or sum(row['bytes'] for row in transfer['spans']) != 9):
            raise ValueError('Presentation extent evidence differs')
    if 'reviewed_transfer_sha256' in audit:
        evidence = (ROOT / 'tools/data/watcom-format-transfer.json').read_bytes()
        if not text_sha_matches(evidence, audit['reviewed_transfer_sha256']):
            raise ValueError('Reviewed attribution transfer digest differs')
        transfer = json.loads(evidence)
        start, end = transfer['transferred']
        if (not 0 <= start < end <= transfer['bytes']
                or transfer['previous_inline'] - (end - start) != transfer['inline_bytes']
                or sum(b - a for a, b in transfer['inline_offsets']) != transfer['inline_bytes']):
            raise ValueError('Invalid reviewed attribution transfer')
    fields = ('compiler_instructions', 'compiler_tables_and_alignment', 'inline_assembly',
              'standalone_assembly', 'unattributed')
    if (audit['target_sha256'] != TARGET_SHA256 or audit['code_bytes'] != 414639
            or sum(audit[field] for field in fields) != audit['code_bytes']
            or type(audit['watcom100a_inline_delta']) is not int
            or not -audit['inline_assembly'] <= audit['watcom100a_inline_delta'] <= audit['compiler_instructions']
            or any(audit[field] < 0 for field in fields)):
        raise ValueError('Invalid compiler attribution audit')
    return audit


# Failed or unresolved marker measurements remain unattributed.
AUDIT = read_attribution_audit()
INLINE_BYTES = AUDIT['inline_assembly']
UNATTRIBUTED_BYTES = AUDIT['unattributed']
COMPILER_TABLE_BYTES = AUDIT['compiler_tables_and_alignment']


def restored_c_bytes(total, counts, unknown):
    """Count instructions emitted from C after separating every other CODE provider."""
    result = total - counts['precompiled'] - counts['combined'] - COMPILER_TABLE_BYTES - unknown
    if result < 0 or unknown < 0:
        raise ValueError('Invalid CODE attribution')
    return result


def attribution_text(c_bytes, asm_bytes, inline=INLINE_BYTES, unknown=UNATTRIBUTED_BYTES,
                     libraries=None):
    total = c_bytes + asm_bytes
    if total != 414639:
        raise ValueError('Invalid CODE attribution')
    if libraries is None:
        libraries, _ = default_library_counts(ROOT / 'tools/data')
    counts = assembly_bytes(asm_bytes, inline, sum(n for _, n in libraries))
    compiler = restored_c_bytes(total, counts, unknown)
    rows = (
        ('Compiler-generated instructions', compiler),
        ('Compiler tables and alignment', COMPILER_TABLE_BYTES),
        ('Inline assembly in C objects', inline),
        ('Standalone assembly, tables and alignment', counts['standalone']),
        ('Precompiled libraries', counts['precompiled']),
        ('Unattributed code', unknown),
    )
    result = [ATTR_START,
        '| CODE attribution (bundled Watcom 10.5) | Bytes | Percent |',
        '| --- | ---: | ---: |',
        *(f'| {name} | {n:,} | {100*n/total:.3f}% |' for name, n in rows),
        f'| **Total CODE** | **{total:,}** | **100.000%** |',
        '',
        f'**Remaining assembly is {counts["combined"]:,} bytes ({100*counts["combined"]/total:.3f}% of CODE).**',
        'This combines standalone and inline assembly from source. Precompiled libraries count separately.',
        '',
        *(['Unresolved marker measurements may include assembly. The known assembly total',
           'excludes those bytes. If all unattributed bytes are assembly, the upper bound is',
           f'{100*(counts["combined"] + unknown)/total:.3f}% of CODE.'] if unknown else
          ['The audit accounts for every CODE byte, including tables and alignment.']),
        'The audit is recorded in `tools/data/watcom-attribution-audit.json`.']
    if libraries:
        result.extend(('', 'The default build uses the following precompiled CODE. Only selected',
                       'ranges count here. Other matches still built from source retain their attribution.',
                       '', '| Dependency | Bytes | Percent of CODE |', '| --- | ---: | ---: |'))
        result.extend(f'| {name} | {size:,} | {100*size/total:.3f}% |' for name, size in libraries)
    return '\n'.join((*result, ATTR_END))


def initialized_bytes(data):
    """Separate the two source providers for stored DATA from CODE attribution."""
    c_data = asm_data = 0
    for span in data['spans']:
        if ('object' in span) == ('binary' in span):
            raise ValueError('Expected one source for each initialized DATA span')
        if type(span['bytes']) is not int or span['bytes'] <= 0:
            raise ValueError('Invalid initialized DATA span size')
        if 'object' in span:
            c_data += span['bytes']
        else:
            asm_data += span['bytes']
    if c_data + asm_data != data['initialized_data_bytes']:
        raise ValueError('Initialized DATA coverage total differs')
    return c_data, asm_data


def historical_assembly(standalone, inline):
    """The mixed build uses assembled source and swaps complete compiler units."""
    return assembly_bytes(standalone, inline + AUDIT['watcom100a_inline_delta'], 0)


def readme_attribution_text(asm_bytes, libraries, font_bytes, matched, initialized):
    c_data, asm_data = initialized
    total = AUDIT['code_bytes']
    reused = sum(n for _, n in libraries)
    counts = assembly_bytes(asm_bytes, INLINE_BYTES, reused)
    compiler = restored_c_bytes(total, counts, UNATTRIBUTED_BYTES)
    standalone, known = counts['standalone'], counts['combined']
    historical = historical_assembly(asm_bytes, INLINE_BYTES)
    delta = historical["inline"] - INLINE_BYTES
    direction = 'more' if delta >= 0 else 'fewer'
    functions = sum(len(module.regions) for module in WATCOM100A_MODULES)
    if not reused <= matched <= total:
        raise ValueError('Invalid complete library match size')
    members = ', '.join(f'{label} ({size:,})' for label, size in libraries if size)
    return '\n'.join((ATTR_START,
        '',
        progress_table(dict(AUDIT, compiler_instructions=compiler, standalone_assembly=asm_bytes,
                            inline_assembly=INLINE_BYTES, compiler_tables_and_alignment=COMPILER_TABLE_BYTES,
                            unattributed=UNATTRIBUTED_BYTES), libraries),
        '',
        '<details>',
        '<summary>Default and mixed builds, assembly and precompiled libraries</summary>',
        '',
        '**Default (10.5)** uses the Watcom compiler included in this repository.',
        f'Of {total:,} CODE bytes, {standalone:,} standalone assembly bytes',
        f'({100*standalone/total:.3f}%, including tables and alignment) and {INLINE_BYTES:,} inline bytes',
        f'({100*INLINE_BYTES/total:.3f}%) make up the remaining assembly.',
        f'Together they account for **{100*known/total:.3f}%** ({known:,} bytes).',
        '',
        f'**ASM to keep** covers {AUDIT["preserved_assembly"]:,} bytes supported by [historical assembly](docs/RECONSTRUCTION.md#when-to-keep-assembly)',
        'or matching inline helpers, including their tables and alignment.',
        f'**ASM to reconstruct** covers the remaining {known - AUDIT["preserved_assembly"]:,} bytes,',
        'including runtime code still under review for a verified library match.',
        'WMAKE / WLINK measures the share compiled and linked in subsystem trials.',
        'It overlaps the source rows.',
        '',
        f'**Restored C** counts {compiler:,} instruction bytes ({100*compiler/total:.3f}%).',
        'It excludes precompiled libraries, inline and standalone assembly, tables and alignment.',
        f'Compiler tables and alignment account for {COMPILER_TABLE_BYTES:,} more bytes.',
        (f'Unattributed code accounts for {UNATTRIBUTED_BYTES:,} bytes ({100*UNATTRIBUTED_BYTES/total:.3f}%).'
         if UNATTRIBUTED_BYTES else 'All CODE bytes are now accounted for.'),
        '',
        f'Precompiled libraries supply **{reused:,} CODE bytes** ({100*reused/total:.3f}%).',
        *([f'The selected members come from {members}.'] if reused else []),
        f'The [complete library members](docs/BINARY-DEPENDENCIES.md#complete-library-matches) match {matched:,} CODE bytes.',
        (f'Our source supplies the other {matched-reused:,} bytes of those members.' if reused else
         'Both profiles build every matched byte from source.'),
        'The [optional comparison](docs/EXACT-BUILD.md#watcom-105-without-precompiled-code) selects library CODE only in place of standalone assembly.',
        '',
        f'**Initialized DATA** is tracked separately. [C objects and assembly](docs/RECONSTRUCTION.md)',
        f'supply {c_data:,} and {asm_data:,} bytes respectively. GRAPH.LIB supplies',
        f'{font_bytes:,} bytes of font data outside CODE. The DOS/4G stub is also a separate binary input.',
        '',
        '**[Mixed (10.5 + 10.0a)](docs/EXACT-BUILD.md#optional-watcom-100a-modules)**',
        f'recompiles {functions} functions in {len(WATCOM100A_MODULES)} complete units with Watcom 10.0a.',
        'The other C units still use 10.5. Both builds match the same demo byte for byte.',
        '',
        f'It uses **{historical["combined"]:,} assembly bytes ({100*historical["combined"]/total:.3f}%)**,',
        f'including {historical["standalone"]:,} standalone ({100*historical["standalone"]/total:.3f}%)',
        f'and {historical["inline"]:,} inline ({100*historical["inline"]/total:.3f}%).',
        'Precompiled libraries supply 0 CODE bytes (0%).',
        *([f'Assembly replaces {reused:,} library bytes from the default build.'] if reused else []),
        f'The 10.0a units use {abs(delta):,} {direction} inline assembly bytes.',
        '',
        '</details>',
        '',
        trial_details(total),
        ATTR_END))


def update_attribution(text, generated):
    if text.count(ATTR_START) != 1 or text.count(ATTR_END) != 1:
        raise ValueError('Expected one attribution block')
    start, end = text.index(ATTR_START), text.index(ATTR_END)
    if end < start:
        raise ValueError('Invalid attribution block')
    return text[:start] + generated + text[end + len(ATTR_END):]


def coverage_text(directory=ROOT / 'tools/data', *, libraries=None):
    def read(name):
        report = json.loads((directory / (name + '.json')).read_text(encoding='utf-8'))
        if report['target_sha256'] != TARGET_SHA256:
            raise ValueError('Coverage target differs: '+name)
        return report

    c, asm = read('matching-routines'), read('matching-assembly')
    total = c['unique_code_bytes'] + asm['unique_code_bytes']
    if total != 414639:
        raise ValueError('CODE coverage total differs')
    data, fonts = read('matching-initialized'), read('matching-graphics-font-dependency')
    c_data, asm_data = initialized_bytes(data)
    if libraries is None:
        libraries, _ = default_library_counts(directory)
    counts = assembly_bytes(asm['unique_code_bytes'], INLINE_BYTES, sum(n for _, n in libraries))
    compiler = restored_c_bytes(total, counts, UNATTRIBUTED_BYTES)
    return '\n'.join((
        START,
        f'- **Restored C** accounts for {compiler:,} instruction bytes ({100*compiler/total:.3f}% of CODE).',
        '  It excludes precompiled libraries, assembly, tables and alignment.',
        f'- The [Watcom object inventory](../tools/data/matching-routines.json) covers {c["routines"]:,} routines',
        f'  and tables totaling {c["unique_code_bytes"]:,} bytes ({100*c["unique_code_bytes"]/total:.2f}% of CODE).',
        f'  These mixed C/inline-assembly objects include {INLINE_BYTES:,} inline bytes',
        f'  and {COMPILER_TABLE_BYTES:,} bytes of compiler tables and alignment.',
        '- [Assembly CODE inventory](../tools/data/matching-assembly.json) lists the assembled source.',
        f'  The default build uses {counts["standalone"]:,} bytes ({100*counts["standalone"]/total:.3f}% of CODE)',
        '  from standalone assembly, including its tables and alignment.',
        f'- [Precompiled libraries](BINARY-DEPENDENCIES.md#complete-library-matches) supply',
        f'  {counts["precompiled"]:,} bytes ({100*counts["precompiled"]/total:.3f}% of CODE) in the default build.',
        '- [Source DATA inventory](../tools/data/matching-initialized.json) covers',
        f'  {data["initialized_data_bytes"]:,} stored bytes. C objects supply {c_data:,} bytes',
        f'  and assembled blocks supply {asm_data:,} bytes.',
        '- [Watcom font dependency](../tools/data/matching-graphics-font-dependency.json) supplies',
        f'  {fonts["dependency_data_bytes"]:,} stored bytes from the pinned `GRAPH.LIB`.',
        END))


def update_document(text, generated):
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError('Expected one generated coverage block')
    start, end = text.index(START), text.index(END)
    if end < start:
        raise ValueError('Invalid coverage block')
    return text[:start] + generated + text[end + len(END):]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    inventory = ROOT / 'tools/data'
    c = json.loads((inventory / 'matching-routines.json').read_text(encoding='utf-8'))
    asm = json.loads((inventory / 'matching-assembly.json').read_text(encoding='utf-8'))
    libraries, matched = default_library_counts(inventory)
    attribution = attribution_text(c['unique_code_bytes'], asm['unique_code_bytes'], libraries=libraries)
    fonts = json.loads((inventory / 'matching-graphics-font-dependency.json').read_bytes())
    initialized = initialized_bytes(json.loads((inventory / 'matching-initialized.json').read_bytes()))
    readme = readme_attribution_text(asm['unique_code_bytes'], libraries, fonts['dependency_data_bytes'],
                                     matched, initialized)
    for path in (ROOT / 'docs/RECONSTRUCTION.md', ROOT / 'README.md',
                 ROOT / 'docs/C-RESTORATION-PROGRESS.md'):
        text = path.read_text(encoding='utf-8')
        if path.name == 'RECONSTRUCTION.md':
            result = update_document(text, coverage_text(libraries=libraries))
        else:
            result = update_attribution(text, readme if path.name == 'README.md' else attribution)
        if args.write:
            path.write_text(result, encoding='utf-8', newline='\n')
        elif result != text:
            parser.exit(1, f'{path.name} is stale; run python tools/restoration_coverage.py --write\n')
    print('PASS: coverage overview matches inventories')


if __name__ == '__main__':
    main()
