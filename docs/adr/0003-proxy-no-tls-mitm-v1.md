# No TLS MITM in v1 outbound proxy

In v1, the outbound proxy inspects full URLs, headers, and payloads for plain HTTP traffic, but only inspects the destination hostname/port on HTTPS `CONNECT` tunnels. Any connection to an undeclared host still triggers a deterministic `BLOCK`, without requiring custom CA certificate generation and trust-store injection inside every `Sandbox`.

## Considered Options

- **TLS MITM with ephemeral CA cert**: Deferred post-v1 due to container trust-store fragility across different Python/Node runtimes during a live hackathon demo.
