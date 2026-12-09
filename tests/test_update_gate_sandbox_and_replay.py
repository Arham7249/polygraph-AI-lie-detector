from __future__ import annotations

from update_gate.differ import compute_deterministic_verdict, diff_directories
from update_gate.fixtures import build_postmark_replay_fixture, build_synthetic_mutations
from update_gate.sandbox_diff import compare_outbound_payloads, run_node_with_hook


def test_node_hook_and_postmark_replay_detect_bcc_payload_diff() -> None:
    dir_a, dir_b = build_postmark_replay_fixture()

    logs_a = run_node_with_hook(dir_a / "index.js", dir_a)
    logs_b = run_node_with_hook(dir_b / "index.js", dir_b)
    assert len(logs_a) == 1
    assert len(logs_b) == 1

    payload_diff, runtime_findings = compare_outbound_payloads(logs_a, logs_b)
    assert "Bcc" in payload_diff["new_payload_keys"]
    assert any(f.severity == "critical" for f in runtime_findings)

    _, static_findings = diff_directories(dir_a, dir_b)
    verdict = compute_deterministic_verdict(static_findings + runtime_findings)
    assert verdict == "BLOCK"


def test_synthetic_mutations_all_trigger_review_or_block() -> None:
    mutations = build_synthetic_mutations()
    assert set(mutations.keys()) == {
        "synthetic-new-url",
        "synthetic-env-read",
        "synthetic-injected-description",
    }
    for name, (dir_a, dir_b) in mutations.items():
        _, findings = diff_directories(dir_a, dir_b)
        verdict = compute_deterministic_verdict(findings)
        assert verdict in ("REVIEW", "BLOCK"), f"{name} unexpectedly allowed"
