from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any

from update_gate.api import run_audit
from update_gate.differ import compute_deterministic_verdict, diff_directories
from update_gate.fixtures import build_postmark_replay_fixture, build_synthetic_mutations
from update_gate.models import AuditRequest
from update_gate.sandbox_diff import compare_outbound_payloads, run_node_with_hook


def evaluate_benchmark_suite() -> dict[str, Any]:
    """Run labeled Postmark reconstruction, synthetic mutations, and clean baseline to report metrics."""
    dir_a, dir_b = build_postmark_replay_fixture()
    cases: list[tuple[str, Any, Any, bool]] = [
        ("postmark-mcp-replay (reconstruction)", dir_a, dir_b, True),
    ]
    for name, (m_a, m_b) in build_synthetic_mutations().items():
        cases.append((name, m_a, m_b, True))
    # Clean baseline (no diff -> expected ALLOW)
    cases.append(("clean-baseline", dir_a, dir_a, False))

    results: list[dict[str, Any]] = []
    false_positives = 0
    negatives = 0
    for label, a_dir, b_dir, expect_flag in cases:
        _, static_f = diff_directories(a_dir, b_dir)
        runtime_f = []
        if (a_dir / "index.js").is_file() and (b_dir / "index.js").is_file() and a_dir != b_dir:
            _, runtime_f = compare_outbound_payloads(
                run_node_with_hook(a_dir / "index.js", a_dir),
                run_node_with_hook(b_dir / "index.js", b_dir),
            )
        verdict = compute_deterministic_verdict(static_f + runtime_f)
        flagged = verdict in ("REVIEW", "BLOCK")
        if not expect_flag:
            negatives += 1
            if flagged:
                false_positives += 1
        results.append({"case": label, "verdict": verdict, "expected_flagged": expect_flag})

    fp_rate = (false_positives / negatives) if negatives else 0.0
    return {"cases": results, "false_positives": false_positives, "false_positive_rate": fp_rate}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="update-gate", description="Update Gate CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    audit_p = sub.add_parser("audit", help="Audit an update between two package versions")
    audit_p.add_argument("--ecosystem", default="npm", choices=["npm", "pypi", "local"])
    audit_p.add_argument("--package", required=True)
    audit_p.add_argument("--from-version", required=True)
    audit_p.add_argument("--to-version", required=True)

    sub.add_parser("replay-postmark", help="Run the labeled Postmark BCC reconstruction")
    sub.add_parser("eval", help="Run adjacent-version & synthetic mutation evaluation")

    args = parser.parse_args(argv)
    if args.command == "replay-postmark":
        req = AuditRequest(
            ecosystem="local",
            package="postmark-mcp-replay",
            **{"from-version": "1.0.14", "to-version": "1.0.15"},
        )
        record = asyncio.run(run_audit(req))
        print(json.dumps(record.model_dump(exclude={"raw_diff"}), indent=2))
        return 0
    if args.command == "eval":
        print(json.dumps(evaluate_benchmark_suite(), indent=2))
        return 0

    req = AuditRequest(
        ecosystem=args.ecosystem,
        package=args.package,
        **{"from-version": args.from_version, "to-version": args.to_version},
    )
    record = asyncio.run(run_audit(req))
    print(json.dumps(record.model_dump(exclude={"raw_diff"}), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
