#!/usr/bin/env python3
"""Check the retry settings of batch Jobs.

A Job that retries without a deadline, cleanup or a failure policy can run
forever or leave finished pods behind. Exit status is 1 if any Job fails a rule.
"""
import sys

import yaml

MAX_BACKOFF_LIMIT = 6  # the API default; higher values hide a broken job


def check_job(job):
    """Return a list of problems for one Job document."""
    name = job.get("metadata", {}).get("name", "<unnamed>")
    spec = job.get("spec", {})
    problems = []

    if "activeDeadlineSeconds" not in spec:
        problems.append(f"{name}: activeDeadlineSeconds is not set")
    if "ttlSecondsAfterFinished" not in spec:
        problems.append(f"{name}: ttlSecondsAfterFinished is not set")

    backoff = spec.get("backoffLimit", MAX_BACKOFF_LIMIT)
    if backoff > MAX_BACKOFF_LIMIT:
        problems.append(
            f"{name}: backoffLimit {backoff} exceeds {MAX_BACKOFF_LIMIT}"
        )

    policy = spec.get("podFailurePolicy")
    if policy:
        restart = spec.get("template", {}).get("spec", {}).get("restartPolicy")
        if restart != "Never":
            problems.append(
                f"{name}: podFailurePolicy needs restartPolicy Never, got {restart}"
            )
        actions = {rule.get("action") for rule in policy.get("rules", [])}
        if "FailJob" not in actions:
            problems.append(f"{name}: podFailurePolicy has no FailJob rule")
    else:
        problems.append(f"{name}: podFailurePolicy is not set")
    return problems


def check_file(path):
    with open(path, encoding="utf-8") as handle:
        docs = list(yaml.safe_load_all(handle))
    problems = []
    for doc in docs:
        if doc and doc.get("kind") == "Job":
            problems.extend(f"{path}: {p}" for p in check_job(doc))
    return problems


def main(paths):
    problems = [p for path in paths for p in check_file(path)]
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
