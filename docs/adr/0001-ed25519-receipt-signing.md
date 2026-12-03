# Ed25519-only receipt signing

We use Ed25519 exclusively for signing `Receipt` payloads (auto-generating an ephemeral dev keypair when no private key is configured) instead of supporting an HMAC-SHA256 fallback. Asymmetric signatures allow the Web UI and downstream verifiers to validate receipts with a public key without ever holding a shared signing secret.

## Considered Options

- **Ed25519 + HMAC-SHA256 fallback**: Rejected because HMAC requires sharing `SIGNING_SECRET` with any verifier (including the Web UI), weakening tamper-evidence and complicating verification logic.
