"""Guard CI event filters without adding a YAML runtime dependency."""
from pathlib import Path
import unittest


CI = (Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml").read_text()


class CITriggerTests(unittest.TestCase):
    def test_master_and_tags_only_on_push_and_default_pr_events(self):
        # An unfiltered pull_request includes opened, synchronize and reopened.
        self.assertEqual(CI.split("\non:\n", 1)[1].split("\npermissions:", 1)[0],
                         "  push:\n    branches: [master]\n    tags: ['**']\n  pull_request:")

    def test_only_superseded_checks_for_the_same_pr_can_be_cancelled(self):
        concurrency = CI.split("\nconcurrency:\n", 1)[1].split("\njobs:", 1)[0]
        self.assertEqual(concurrency.strip(), (
            "group: ${{ github.workflow }}-${{ github.event_name }}-"
            "${{ github.event.pull_request.number || github.run_id }}\n"
            "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}"
        ))
