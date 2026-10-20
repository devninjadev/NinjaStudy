# Changes

## 1.0.1 — 2026-10-20

- Default authorized Notion additions to one dedicated worker agent per distinct work, including single-work requests when delegation is available.
- Dispatch concurrently within host capacity and refill free slots immediately; keep one-item manifests, checkpoints and main/raw ownership isolated.
- Share run-level authentication/schema discovery, reconcile duplicate ownership and uncertain creates, and retain per-work source preservation and persisted readback.
- Document coordinator handoffs for tools unavailable to a worker and the explicit fallback when the host has no delegation capability.

## 1.0.0 — 2026-10-07

- Package the existing Notion Reference Curator skill with its helper scripts and references.
- Add ChatGPT Chat / connected Notion app runtime selection and recovery/readback instructions.
- Preserve embedded PDF text first and GPT native visual transcription of affected pages.
- Declare the verified Notion app dependency and include a shared light/dark-background icon.
- Preserve paired academic and scrap destinations, original files, ratings and thumbnail requirements.
