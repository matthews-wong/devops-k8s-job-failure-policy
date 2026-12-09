# devops-k8s-job-failure-policy

A batch `Job` that fails fast on errors that retrying cannot fix and retries
the ones it can. It uses `podFailurePolicy` to tell the two apart, and a small
checker keeps the retry settings consistent.

## Behaviour

- Exit code 64 (bad input) fails the Job immediately, no retries.
- Pod disruptions (node drain, preemption) are ignored and do not count
  against `backoffLimit`.
- Any other failure is retried up to `backoffLimit`, with exponential backoff.
- `activeDeadlineSeconds` bounds the total run time.
- Finished Jobs are deleted after `ttlSecondsAfterFinished`.

## Layout

- `manifests/` namespace, service account and the Job
- `scripts/` retry-settings checker
- `tests/` unit tests for the checker

## Validate

```sh
make validate
```

Needs `kubeconform` and Python 3 with PyYAML.

## What the checker enforces

`scripts/check_job.py` fails a Job that has no `activeDeadlineSeconds`, no
`ttlSecondsAfterFinished`, a `backoffLimit` above 6, or no `podFailurePolicy`
with a `FailJob` rule. A failure policy also needs `restartPolicy: Never`.

The manifests are checked with `kubeconform -strict` against Kubernetes 1.33.
`DisruptionTarget` handling needs a cluster with `podFailurePolicy` enabled
(stable since 1.31); it was not run against a live cluster here.
