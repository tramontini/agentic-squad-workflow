---
name: gcp
description: Use for Google Cloud service identity and resource configuration.
---

# Google Cloud service identity and resource configuration

Map each workload to its service account, resource scope and required permissions. Distinguish build identities from runtime identities. Check project and region selection, retry delivery and duplicate events.

## Verification

Compare the intended resource policy with the proposed change. Verify least privilege, timeout boundaries and local failure handling through fixtures. Do not read live credentials or mutate cloud resources.
