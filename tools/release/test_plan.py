"""Exercise version changes and permissions without writing to a repository."""
import unittest

from plan import MAIN, PROJECT, decide, version_number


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


if __name__ == '__main__':
    unittest.main()
