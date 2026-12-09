# 03: Node Preload Hook, Differential Sandbox & Postmark Replay

**What to build:** Build the Node preload hook that intercepts outbound HTTP/HTTPS requests, records request bodies, and returns canned replies so zero traffic leaves the sandbox; wire the Sandcovery runner (with local subprocess fallback and dummy-only credentials); compare outbound request bodies between version A and version B; and ship the clearly labeled Postmark `BCC` reconstruction plus 3 labeled synthetic true-positive mutations (new URL, new env read, injected tool description).

**Blocked by:** 01: Core Audit API, Bearer Auth & Version Diff Tracer Bullet

**Status:** ready-for-agent

- [ ] Node preload hook captures outbound request method, URL, headers, and body to a structured log and returns canned responses without making external network connections.
- [ ] Differential runner executes version A and version B with dummy credentials only (Sandcovery adapter when `SANDCOVERY_API_KEY` is configured, local subprocess fallback otherwise) and diffs captured outbound request bodies.
- [ ] Clearly labeled Postmark `BCC` reconstruction triggers `BLOCK` with line-level and payload-level evidence (`bcc` field added in version B).
- [ ] Three clearly labeled synthetic mutations (new URL, new env read, injected tool description) are included and verified as true positives.
