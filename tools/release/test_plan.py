"""Exercise version changes and permissions without writing to a repository."""
import unittest

from plan import MAIN, PROJECT, decide, version_number


class ReleasePlan(unittest.TestCase):
    def test_new_version(self):
        self.assertTrue(decide('push', MAIN, PROJECT, '3.002', '3.001'))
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

    def test_invalid(self):
        for version in ('3.0', 'v3.001', '3.001-rc', '03.100', '32768.000', '3.001\nmode=release'):
            with self.assertRaises(ValueError):
                version_number(version)
        with self.assertRaises(ValueError):
            decide('push', MAIN, PROJECT, '3.000', '3.001')


if __name__ == '__main__':
    unittest.main()
