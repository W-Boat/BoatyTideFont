"""Find an exact candidate for an upstream version bump. Missing evidence means rebuild."""
import json
import os
import re
import subprocess

from plan import MAIN, PROJECT, version_number


def api(path):
    return json.loads(subprocess.check_output(
        ['gh', 'api', '--hostname', 'github.com', f'repos/{PROJECT}/{path}'], timeout=15))


def unchanged(sha):
    # The candidate job updates generated files only. Require the actual source
    # commit in our history and identical CI instructions on both sides.
    for args in (['merge-base', '--is-ancestor', sha, 'HEAD'],
                 ['diff', '--quiet', sha, 'HEAD', '--', '.github', 'tools/release', 'VERSION', 'source']):
        if subprocess.run(['git', *args], timeout=15).returncode:
            return False
    return True


def find(tag, tree, get=api, same=unchanged):
    version_number(tag.removeprefix('v'))
    if not tag.startswith('v') or not re.fullmatch('[0-9a-f]{40}', tree):
        return None
    branch = 'release/' + tag[1:]
    name = f'BoatyTide-approved-{tag}-{tree}'
    receipts = get(f'actions/artifacts?name={name}&per_page=10')['artifacts']
    for receipt in receipts:
        if receipt['name'] != name or receipt['expired']:
            continue
        origin = receipt['workflow_run']
        run, sha = origin['id'], origin['head_sha']
        if (type(run) is not int or run <= 0 or origin['head_branch'] != branch
                or origin['repository_id'] != origin['head_repository_id']
                or not re.fullmatch('[0-9a-f]{40}', sha) or not same(sha)):
            continue
        path = f'actions/runs/{run}'
        info = get(path)
        if not (info['repository']['full_name'] == info['head_repository']['full_name'] == PROJECT
                and info['id'] == run and info['path'] == '.github/workflows/font.yml'
                and info['event'] == 'workflow_dispatch' and info['head_branch'] == branch
                and info['head_sha'] == sha and info['conclusion'] == 'success'):
            continue
        jobs = get(path + '/jobs?filter=latest&per_page=100')
        if (len(jobs['jobs']) != jobs['total_count']
                or any(j['conclusion'] not in ('success', 'skipped') for j in jobs['jobs'])
                or not any(
                j['name'] == '将已校验的制品同步到候选分支' and j['conclusion'] == 'success'
                and j['run_id'] == run and j['head_sha'] == sha for j in jobs['jobs'])):
            continue
        entries = get(path + '/artifacts?per_page=100')
        matches = [a for a in entries['artifacts'] if a['name'] == 'BoatyTide-' + tag]
        if len(entries['artifacts']) != entries['total_count'] or len(matches) != 1:
            continue
        item = matches[0]
        if (item['workflow_run'] == origin and not item['expired'] and 0 < item['size_in_bytes'] < 1024**3
                and re.fullmatch('sha256:[0-9a-f]{64}', item['digest'] or '')
                and type(item['id']) is int and item['id'] > 0):
            return run, item['id']
    return None


def main():
    if (os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_REF'], os.environ['GITHUB_EVENT_NAME']) != (PROJECT, MAIN, 'push'):
        return
    tree = subprocess.check_output(['git', 'rev-parse', 'HEAD^{tree}'], encoding='ascii').strip()
    try:
        match = find(os.environ['TAG'], tree)
    except (KeyError, ValueError, TypeError, OSError, subprocess.SubprocessError) as exc:
        print('Candidate lookup unavailable:', type(exc).__name__)
        match = None
    if not match:
        print('No verified candidate for this tree. Running the full build.')
        return
    run, artifact = match
    print(f'Using verified run {run}, artifact {artifact} for {tree}')
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf8') as out:
        print(f'run={run}\nartifact={artifact}', file=out)


if __name__ == '__main__':
    main()
