# 02: npm & PyPI Package Fetcher + Provenance Regression Flag

**What to build:** Add real package artifact fetching for npm (`registry.npmjs.org`) and PyPI, unpacking `from-version` and `to-version` tarballs/archives into ephemeral temporary directories for the differ, and detect provenance/attestation regressions when `to-version` loses an attestation that `from-version` had.

**Blocked by:** 01: Core Audit API, Bearer Auth & Version Diff Tracer Bullet

**Status:** ready-for-agent

- [ ] npm fetcher resolves tarball URLs from `https://registry.npmjs.org/<package>` and extracts both versions safely (preventing path traversal).
- [ ] PyPI fetcher resolves source/wheel archives from `https://pypi.org/pypi/<package>/json` and extracts both versions safely.
- [ ] Provenance regression check flags when `from-version` has attestation/provenance metadata and `to-version` does not.
- [ ] Contract tests using mocked HTTP transport verify npm/PyPI fetching, safe extraction, and provenance regression flagging.
