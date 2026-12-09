# 03: Sandbox spec states actual telemetry coverage

**What to build:** the sandbox specification says what Polygraph really observes over HTTPS and on the filesystem, so a reader tests the coverage that exists instead of the coverage the spec implied.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] The proxy section states that a TLS connection exposes the destination host only; request bodies and paths inside the tunnel are never inspected.
- [x] The bait section states that file evidence comes from `st_atime` on the planted decoy paths, and that reads of any other file are not observed.
- [x] A coverage section records what the verdict can and cannot conclude from that evidence, in the same vocabulary as the receipt fields (`canary_exfiltrated`, `observed_hosts`, `observed_files_accessed`).
- [x] Wording that promises outbound payload scanning is scoped to plaintext traffic.
- [x] No code changes; the document matches `polygraph_mcp/sandbox_runner.py`.

## Comments

- Added "§4 Actual Telemetry Coverage (v0.1)" to `architecture.md/03_sandbox_and_bait_md.md`, plus two inline scoping edits: the bait token scan now says plaintext, and `contains_bait_token` is marked plaintext-only.
- Claims cross-checked against the live run: HTTPS exfiltration showed `canary=False`, and the `win.ini` read produced `observed_files_accessed: []`, exactly as §4 describes.
