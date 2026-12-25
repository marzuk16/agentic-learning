# agents/kubernetes/

**Status: placeholder. No code yet.**

## Purpose

The Kubernetes Agent analyses Kubernetes configuration and deployment
problems: reviews manifests, explains why a workload is unhealthy, and
suggests fixes.

## Example requests

- "Why is this pod in CrashLoopBackOff?"
- "Review this Deployment manifest for problems."
- "What is missing for this service to be reachable from the ingress?"

## Planned layout (same shape as `agents/planner`)

```text
kubernetes/
├── agent.py      # KubernetesAgent
├── prompts.py
└── schemas.py    # e.g. Diagnosis(cause, evidence, suggested_fix)
```

## Needs

- `app/tools/kubernetes` (read-only: get, describe, logs, parse manifests).
- Tool calling in the LLM layer.
- Human approval in the workflow before anything that would change a cluster.
  This agent should diagnose and propose, never apply.
