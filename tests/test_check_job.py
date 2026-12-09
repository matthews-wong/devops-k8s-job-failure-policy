import copy
import os
import sys
import unittest

import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import check_job  # noqa: E402

JOB_PATH = os.path.join(os.path.dirname(__file__), "..", "manifests", "job.yaml")


def load_job():
    with open(JOB_PATH, encoding="utf-8") as handle:
        return yaml.safe_load(handle)


class CheckJobTest(unittest.TestCase):
    def setUp(self):
        self.job = load_job()

    def mutated(self, mutate):
        job = copy.deepcopy(self.job)
        mutate(job)
        return check_job.check_job(job)

    def test_shipped_manifest_is_clean(self):
        self.assertEqual(check_job.check_job(self.job), [])

    def test_missing_deadline(self):
        problems = self.mutated(lambda j: j["spec"].pop("activeDeadlineSeconds"))
        self.assertEqual(len(problems), 1)
        self.assertIn("activeDeadlineSeconds", problems[0])

    def test_missing_ttl(self):
        problems = self.mutated(lambda j: j["spec"].pop("ttlSecondsAfterFinished"))
        self.assertIn("ttlSecondsAfterFinished", problems[0])

    def test_backoff_limit_too_high(self):
        problems = self.mutated(lambda j: j["spec"].update(backoffLimit=20))
        self.assertIn("backoffLimit 20", problems[0])

    def test_failure_policy_needs_restart_never(self):
        def mutate(j):
            j["spec"]["template"]["spec"]["restartPolicy"] = "OnFailure"

        problems = self.mutated(mutate)
        self.assertIn("restartPolicy Never, got OnFailure", problems[0])

    def test_missing_failure_policy(self):
        problems = self.mutated(lambda j: j["spec"].pop("podFailurePolicy"))
        self.assertIn("podFailurePolicy is not set", problems[0])

    def test_policy_without_fail_job_rule(self):
        def mutate(j):
            j["spec"]["podFailurePolicy"]["rules"] = [
                r for r in j["spec"]["podFailurePolicy"]["rules"]
                if r["action"] != "FailJob"
            ]

        problems = self.mutated(mutate)
        self.assertIn("no FailJob rule", problems[0])


if __name__ == "__main__":
    unittest.main()
