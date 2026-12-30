"""Exercise version changes and permissions without writing to a repository."""
import unittest

from plan import MAIN, PROJECT, decide, version_number
from reuse import find


class ReleasePlan(unittest.TestCase):
    def test_new_version(self):
        self.assertTrue(decide('push', MAIN, PROJECT, '3.002', '3.001'))
        self.assertTrue(decide('push', MAIN, PROJECT, '3.003', '3.002'))
        self.assertTrue(decide('push', MAIN, PROJECT, '3.001', '3.000'))
        self.assertTrue(decide('push', MAIN, PROJECT, '3.010', '3.009'))
        self.assertTrue(decide('push', MAIN, PROJECT, '4.000', '3.999'))

    def test_checks_only(self):
        self.assertFalse(decide('push', MAIN, PROJECT, '3.001', '3.001'))
        self.assertFalse(decide('pull_request', MAIN, PROJECT, '3.002', '3.001'))
        self.assertFalse(decide('push', 'refs/heads/test', PROJECT, '3.002', '3.001'))
        self.assertFalse(decide('push', MAIN, 'example/fork', '3.002', '3.001'))
        self.assertFalse(decide('push', MAIN, PROJECT, '3.002'))

    def test_explicit_retry(self):
        branch = 'refs/heads/release/3.002'
        self.assertFalse(decide('workflow_dispatch', branch, PROJECT, '3.002'))
        with self.assertRaises(ValueError):
            decide('workflow_dispatch', branch, PROJECT, '3.002', requested='v3.002')
        self.assertFalse(decide('workflow_dispatch', MAIN, PROJECT, '3.001'))
        self.assertTrue(decide('workflow_dispatch', MAIN, PROJECT, '3.001', requested='v3.001'))
        with self.assertRaises(ValueError):
            decide('workflow_dispatch', MAIN, PROJECT, '3.001', requested='v3.000')
        self.assertTrue(decide('workflow_dispatch', MAIN, PROJECT, '3.003', requested='v3.003'))

    def test_candidate_never_publishes(self):
        branch = 'refs/heads/release/3.002'
        self.assertFalse(decide('workflow_dispatch', branch, PROJECT, '3.002', stage_candidate=True))
        for event, ref, repo, tag in [
            ('workflow_dispatch', MAIN, PROJECT, ''),
            ('workflow_dispatch', MAIN, PROJECT, 'v3.002'),
            ('workflow_dispatch', branch, PROJECT, 'v3.002'),
            ('workflow_dispatch', branch, 'example/fork', ''),
            ('workflow_dispatch', 'refs/heads/release/3.001', PROJECT, ''),
            ('push', branch, PROJECT, ''), ('pull_request', branch, PROJECT, ''),
        ]:
            with self.assertRaises(ValueError):
                decide(event, ref, repo, '3.002', requested=tag, stage_candidate=True)
        branch = 'refs/heads/release/3.003'
        self.assertFalse(decide('workflow_dispatch', branch, PROJECT, '3.003', stage_candidate=True))
        for event, ref, requested in [
            ('workflow_dispatch', MAIN, ''), ('workflow_dispatch', MAIN, 'v3.003'),
            ('workflow_dispatch', 'refs/heads/release/3.002', ''), ('push', branch, ''),
        ]:
            with self.assertRaises(ValueError):
                decide(event, ref, PROJECT, '3.003', requested=requested, stage_candidate=True)

    def test_invalid(self):
        for version in ('3.0', 'v3.001', '3.001-rc', '03.100', '32768.000', '3.001\nmode=release'):
            with self.assertRaises(ValueError):
                version_number(version)
        with self.assertRaises(ValueError):
            decide('push', MAIN, PROJECT, '3.000', '3.001')


class CandidateReuse(unittest.TestCase):
    def setUp(self):
        self.tag, self.tree = 'v3.003', 'b' * 40
        self.origin = dict(id=123, head_sha='a' * 40, head_branch='release/3.003',
                           repository_id=1, head_repository_id=1)
        self.receipt = dict(name='BoatyTide-approved-' + self.tag + '-' + self.tree,
                            expired=False, workflow_run=self.origin)
        self.run = dict(**self.origin, repository=dict(full_name=PROJECT), head_repository=dict(full_name=PROJECT),
                        path='.github/workflows/font.yml', event='workflow_dispatch', conclusion='success')
        self.sync = dict(name='将已校验的制品同步到候选分支', conclusion='success', run_id=123, head_sha='a' * 40)
        self.item = dict(name='BoatyTide-' + self.tag, workflow_run=dict(self.origin), id=456,
                         expired=False, size_in_bytes=100, digest='sha256:' + 'c' * 64)
        self.routes = {'actions/artifacts?name=' + self.receipt['name'] + '&per_page=10': dict(artifacts=[self.receipt]),
                       'actions/runs/123': self.run,
                       'actions/runs/123/jobs?filter=latest&per_page=100': dict(total_count=1, jobs=[self.sync]),
                       'actions/runs/123/artifacts?per_page=100': dict(total_count=1, artifacts=[self.item])}

    def lookup(self, tree=None, history=True):
        return find(self.tag, tree or self.tree, lambda p: self.routes.get(p, {'artifacts': []}),
                    lambda sha: history and sha == 'a' * 40)

    def test_same_tree(self):
        self.assertEqual(self.lookup(), (123, 456))
        self.assertIsNone(self.lookup(tree='c' * 40))
        self.assertIsNone(self.lookup(history=False))

    def test_untrusted_or_unavailable(self):
        for target, field, value in [
            (self.receipt, 'expired', True), (self.origin, 'head_repository_id', 2),
            (self.run, 'head_branch', 'main'), (self.run, 'head_sha', 'e' * 40),
            (self.run, 'event', 'pull_request'), (self.run, 'path', '.github/workflows/other.yml'),
            (self.run, 'conclusion', 'cancelled'), (self.sync, 'conclusion', 'skipped'),
            (self.item, 'expired', True), (self.item, 'digest', ''), (self.item, 'id', '123'),
            (self.item, 'name', 'BoatyTide-v3.002'), (self.item, 'workflow_run', {'id': 234})
        ]:
            with self.subTest(field=field, value=value):
                old = target[field]
                target[field] = value
                self.assertIsNone(self.lookup())
                target[field] = old

    def test_ambiguous(self):
        group = self.routes['actions/runs/123/artifacts?per_page=100']
        group.update(total_count=2, artifacts=[self.item, dict(self.item, id=789)])
        self.assertIsNone(self.lookup())

    def test_partial_or_failed_run(self):
        group = self.routes['actions/runs/123/jobs?filter=latest&per_page=100']
        group['total_count'] = 2
        self.assertIsNone(self.lookup())
        group['jobs'].append(dict(self.sync, name='build', conclusion='failure'))
        self.assertIsNone(self.lookup())


if __name__ == '__main__':
    unittest.main()
