"""Choose a release from the version recorded in the push, never from a moving branch."""
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAIN = 'refs/heads/main'
PROJECT = 'W-Boat/BoatyTideFont'
FIRST_BASE = '803c03df69b7fa05daccdf1e40043d5c59c62531'


def version_number(value):
    if not re.fullmatch(r'[1-9][0-9]{0,4}\.[0-9]{3}', value) or int(value.split('.')[0]) >= 32768:
        raise ValueError('VERSION must be an OpenType version such as 3.001')
    return tuple(map(int, value.split('.')))


def version_at(commit):
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Invalid commit')
    if commit == '0' * 40:
        return None
    if commit == FIRST_BASE:
        # The last release tree before VERSION was introduced.
        return '3.000'
    # A missing commit is an error. A tree without VERSION is the initial setup.
    def read(*args):
        return subprocess.check_output(['git', '-C', str(ROOT), *args], encoding='ascii').strip()
    if read('ls-tree', '--name-only', commit, '--', 'VERSION'):
        return read('show', commit + ':VERSION')
    return None


def decide(event, branch, project, current, previous=None, requested='', stage_candidate=False):
    target = version_number(current)
    tag = 'v' + current
    if stage_candidate:
        if (event != 'workflow_dispatch' or project != PROJECT or requested
                or branch != 'refs/heads/release/' + current):
            raise ValueError('Staging requires the matching upstream release branch and an empty tag')
        return False
    if project != PROJECT or branch != MAIN:
        if requested:
            raise ValueError('Publishing is limited to the upstream main branch')
        return False
    if event == 'workflow_dispatch':
        if requested and requested != tag:
            raise ValueError('The manual release tag must match VERSION exactly')
        return requested == tag
    if event != 'push' or previous is None:
        return False
    baseline = version_number(previous)
    if target < baseline:
        raise ValueError('VERSION must not decrease on main')
    return target > baseline


def main():
    env = os.environ
    event = env['GITHUB_EVENT_NAME']
    data = json.loads(Path(env['GITHUB_EVENT_PATH']).read_text('utf8'))
    current = (ROOT/'VERSION').read_text('ascii').strip()
    previous = version_at(data['before']) if event == 'push' else None
    inputs = (data.get('inputs') or {}) if event == 'workflow_dispatch' else {}
    requested = inputs.get('publish_tag', '')
    staging = inputs.get('stage_candidate') in ('true', True)
    publishing = decide(event, env['GITHUB_REF'], env['GITHUB_REPOSITORY'], current, previous, requested, staging)
    mode = 'release' if publishing else 'build'
    print(f'{mode} v{current} (previous VERSION: {previous})')
    with open(env['GITHUB_OUTPUT'], 'a', encoding='utf8') as out:
        print(f'mode={mode}\ntag=v{current}', file=out)


if __name__ == '__main__':
    main()
