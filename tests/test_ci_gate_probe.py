"""Temporary failure used to verify the pull-request CI gate."""

import unittest


class TestCIGateProbe(unittest.TestCase):
    def test_ci_blocks_a_failing_regression(self):
        self.fail("Controlled CI failure for release-gate evidence")
