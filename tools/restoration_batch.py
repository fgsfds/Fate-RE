"""Accumulate focused checks in scratch. Only the normal full build closes a batch."""
import json

from compare_exe import TARGET_SHA256
from restoration_build import digest, write_json
from validation_workflow import validation_inputs


def historical_choices(selector, names):
    from build_watcom100a import MODULES
    owners = {name + '.obj' for name in names}
    return [m for m in MODULES if any(selector.rstrip('_') == s.rstrip('_') for _, _, s in m.regions)
            or selector in (m.unit.name, m.name) or owners.intersection(m.replaces)]


def select(selectors, resolve, with_kit):
    from build_watcom100a import MODULES
    historical = {alias: m for m in MODULES for alias in (m.unit.name, m.name)}
    names, modules = set(), {}
    for selector in selectors:
        if selector in historical:
            if not with_kit:
                raise ValueError(f'{selector} requires --watcom100a')
            module = historical[selector]
            modules[module.name] = module
            continue
        requested = {unit.name for unit in resolve(selector)}
        names.update(requested)
        if with_kit:
            modules.update((m.name, m) for m in historical_choices(selector, requested))
    if not names and not modules:
        raise ValueError('Empty batch selection')
    return sorted(names), list(modules.values())


def batch(args, resolve, targeted, full_build):
    """Recheck the union, even if an earlier compile already updated its object cache."""
    if bool(args.finish) == bool(args.routines):
        raise ValueError('Supply routines for a focused check or --finish alone for full validation')
    path = args.build / 'batch-validation.json'
    prior = json.loads(path.read_bytes()) if path.exists() else {}
    if (not isinstance(prior, dict) or not isinstance(prior.get('selectors', []), list)
            or not all(isinstance(s, str) and s for s in prior.get('selectors', []))
            or prior and (prior.get('reference_sha256') != TARGET_SHA256
                          or prior.get('status') not in ('pending', 'focused', 'closed'))):
        raise ValueError('Invalid batch report. Use another scratch directory.')
    if prior.get('status') == 'closed':
        prior = {}
    if prior.get('watcom100a') and not args.watcom100a:
        raise ValueError('Keep --watcom100a for this batch, including the final full build')
    selectors = sorted(set(prior.get('selectors', [])) | set(args.routines))
    if not selectors:
        raise ValueError('No open batch in this build directory')
    args.build.mkdir(parents=True, exist_ok=True)
    state = dict(status='pending', selectors=selectors, watcom100a=bool(args.watcom100a),
                 whole_image_verified=False, reference_sha256=TARGET_SHA256)
    if args.finish:
        write_json(path, state)
        status = full_build(args)
        if status:
            return status
        receipt = args.build / 'validation.json'
        report = json.loads(receipt.read_bytes())
        if (report.get('mode') != 'full' or report.get('status') != 'passed'
                or not report.get('reference_compared') or not report.get('whole_image_verified')
                or report.get('executable_sha256') != TARGET_SHA256
                or report.get('validation_inputs') != validation_inputs()
                or args.watcom100a and 'wat100a/FATE.EXE' not in report.get('artifact_hashes', {})):
            raise ValueError('Missing or stale full validation for the selected profiles')
        write_json(path, dict(state, status='closed', whole_image_verified=True,
                              validation_sha256=digest(receipt)))
        print(f'Closed batch of {len(selectors)} selectors. Acceptance report: {receipt}')
        return 0

    names, modules = select(selectors, resolve, args.watcom100a)
    write_json(path, state)
    snapshot = validation_inputs()
    checks = {}
    if modules:
        from build_watcom100a import probe_modules
        checks = probe_modules(args.reference, args.watcom100a.resolve(), modules)
    focused = {}
    if names:
        focused = targeted(args, names)
    if validation_inputs() != snapshot or digest(args.reference) != TARGET_SHA256:
        raise ValueError('Inputs changed during the batch. Rerun the focused checks.')
    write_json(path, dict(state, status='focused', objects=names, historical_modules=checks,
                          fixtures=focused.get('fixtures', []), unit_keys=focused.get('unit_keys', {}),
                          validation_inputs=snapshot))
    print(f'Focused checks only. {len(names)} bundled units, {len(checks)} historical modules. '
          'Freeze inputs and run batch --finish before publishing.')
    return 0
