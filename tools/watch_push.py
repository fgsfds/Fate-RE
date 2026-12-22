"""Follow one public main push without blocking the next research batch."""
import argparse
import json
import re
import time
from urllib.request import urlopen


def select_run(runs, sha):
    matches = [r for r in runs if r['head_sha'] == sha and r['event'] == 'push'
               and r['head_branch'] == 'main' and r['name'] == 'Build and verify Fate']
    return max(matches, key=lambda r: r['id'], default=None)


def watch(sha, timeout=1800):
    if not re.fullmatch('[0-9a-f]{40}', sha):
        raise ValueError('Supply the full pushed commit SHA')
    url = ('https://api.github.com/repos/fgsfds/Fate-RE/actions/workflows/build.yml/runs'
           f'?event=push&branch=main&head_sha={sha}')
    deadline = time.monotonic() + timeout
    previous = None
    while time.monotonic() < deadline:
        with urlopen(url, timeout=30) as stream:
            run = select_run(json.load(stream)['workflow_runs'], sha)
        state = (run['status'], run['conclusion'], run['html_url']) if run else ('pending',)
        if state != previous:
            print(sha, *state, flush=True)
            previous = state
        if state[0] == 'completed':
            return 0 if state[1] == 'success' else 1
        time.sleep(45)
    raise TimeoutError('CI result still unknown. Check the same push before publishing again.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sha')
    raise SystemExit(watch(parser.parse_args().sha))
