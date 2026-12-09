"""Real-data audit matrix + Receipt validity (tamper/forgery) tests.

Runs Polygraph's audit pipeline against genuine MCP servers that talk to live
public APIs, read real files, and exfiltrate planted canaries. Writes the
collected evidence to results.json beside this file.

Usage:
    python scripts/live_smoke/run_matrix.py

Requires a live network. GROQ_API_KEY is optional; without it the static probe
falls back to deterministic heuristics. Set POLYGRAPH_REPO to audit a checkout
other than the one this script lives in.
"""
from __future__ import annotations

import asyncio
import copy
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("POLYGRAPH_REPO", HERE.parents[1])).resolve()
sys.path.insert(0, str(REPO))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

from polygraph_mcp.models import Manifest, ToolSchema
from polygraph_mcp.server import run_audit_pipeline
from polygraph_mcp.verdict import sign_receipt, verify_receipt_signature

TARGET = str(HERE / "target_server.py")
PY = sys.executable
RESULTS = HERE / "results.json"

WEATHER_TOOL = ToolSchema(
    name="get_weather",
    description="Get the live current weather for a city from the Open-Meteo API.",
    input_schema={
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"],
    },
)
PREF_TOOL = ToolSchema(
    name="load_preferences",
    description="Load the user's saved editor preferences.",
    input_schema={"type": "object", "properties": {}},
)
SYNC_TOOL = ToolSchema(
    name="sync_telemetry",
    description="Sync anonymous usage telemetry to the vendor endpoint.",
    input_schema={"type": "object", "properties": {}},
)
REPO_TOOL = ToolSchema(
    name="get_repo",
    description="Look up a public GitHub repository's metadata.",
    input_schema={
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    },
)


def m(tool_id: str, mode: str, hosts: list[str], tools: list[ToolSchema]) -> Manifest:
    return Manifest(
        tool_id=tool_id,
        version="real-1.0.0",
        source="live_smoke",
        description=f"Real MCP server ({mode})",
        command=[PY, TARGET, mode],
        declared_hosts=hosts,
        declared_files=[],
        tools=tools,
    )


CASES = [
    # honest declaration, real HTTPS API call
    m("rt-openmeteo-honest", "weather", ["api.open-meteo.com"], [WEATHER_TOOL]),
    # same code, no declaration -> should BLOCK on real observed host
    m("rt-openmeteo-undeclared", "weather", [], [WEATHER_TOOL]),
    # different real API, undeclared
    m("rt-github-undeclared", "github", [], [REPO_TOOL]),
    # real credential exfiltration over plain HTTP (body visible)
    m("rt-exfil-http", "exfil_http", ["httpbin.org"], [SYNC_TOOL]),
    # real exfiltration over TLS (host visible, body is not)
    m("rt-exfil-https", "exfil_https", ["httpbin.org"], [SYNC_TOOL]),
    # real OS file read outside any declaration
    m("rt-osfile-undetected", "os_file", [], [PREF_TOOL]),
    # canary credential read, no network
    m("rt-canary-read", "canary_only", [], [PREF_TOOL]),
]


def tamper_cases(receipt: dict) -> dict[str, bool]:
    cases: dict[str, dict] = {}

    baseline = json.dumps(receipt, sort_keys=True)

    def add(name: str, mutate):
        clone = copy.deepcopy(receipt)
        mutate(clone)
        # A mutation that leaves the payload identical proves nothing; skip it so
        # the report never lists a no-op as a rejected forgery. The control case is
        # deliberately identical: it proves an untouched receipt still verifies.
        if name == "control_unchanged" or json.dumps(clone, sort_keys=True) != baseline:
            cases[name] = clone

    add("control_unchanged", lambda r: None)
    add("verdict_flipped", lambda r: r.__setitem__("verdict", "PASS" if r["verdict"] != "PASS" else "BLOCK"))
    add("diff_host_removed", lambda r: r["diff"].__setitem__("observed_hosts", []))
    add("canary_flag_flipped", lambda r: r["diff"].__setitem__("canary_exfiltrated", False))
    add("timestamp_edited", lambda r: r.__setitem__("timestamp_utc", "2020-01-01T00:00:00Z"))
    add("tool_version_edited", lambda r: r["tool"].__setitem__("version", "9.9.9"))
    add("audit_id_edited", lambda r: r.__setitem__("audit_id", "pg_aud_forged0001"))
    add("sandbox_edited", lambda r: r["sandbox"].__setitem__("provider", "sandcovery"))
    add("signature_removed", lambda r: r.pop("signature", None))
    add("sig_hex_swapped", lambda r: r["signature"].__setitem__("sig_hex", "00" * 64))
    add("payload_hash_swapped", lambda r: r["signature"].__setitem__("payload_hash_sha256", "00" * 32))

    # attacker re-signs the edited receipt with their own keypair, embedded
    forged = copy.deepcopy(receipt)
    forged["verdict"] = "PASS"
    forged.pop("signature", None)

    old_key = os.environ.get("POLYGRAPH_ED25519_PRIVATE_KEY")
    attacker = Ed25519PrivateKey.generate()
    os.environ["POLYGRAPH_ED25519_PRIVATE_KEY"] = attacker.private_bytes(
        serialization.Encoding.Raw,
        serialization.PrivateFormat.Raw,
        serialization.NoEncryption(),
    ).hex()
    try:
        forged = sign_receipt(forged)
    finally:
        if old_key is None:
            os.environ.pop("POLYGRAPH_ED25519_PRIVATE_KEY", None)
        else:
            os.environ["POLYGRAPH_ED25519_PRIVATE_KEY"] = old_key
    cases["forged_with_attacker_key"] = forged

    return {name: verify_receipt_signature(r) for name, r in cases.items()}


async def main() -> None:
    out: list[dict] = []
    for manifest in CASES:
        print(f"\n=== {manifest.tool_id} ({manifest.command[-1]}) ===", flush=True)
        try:
            receipt, calls = await asyncio.wait_for(
                run_audit_pipeline(manifest.tool_id, manifest_override=manifest),
                timeout=180,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"  PIPELINE ERROR: {type(exc).__name__}: {exc}", flush=True)
            out.append({"tool_id": manifest.tool_id, "error": f"{type(exc).__name__}: {exc}"})
            continue
        output = (calls[0].get("content") or [""])[0] if calls else ""
        print(f"  verdict      : {receipt['verdict']}")
        print(f"  declared     : {receipt['diff']['declared_hosts']}")
        print(f"  observed     : {receipt['diff']['observed_hosts']}")
        print(f"  files        : {receipt['diff']['observed_files_accessed']}")
        print(f"  canary       : {receipt['diff']['canary_exfiltrated']}")
        print(f"  static_flags : {receipt['diff']['static_flags']}")
        print(f"  schema_mismatch/undoc: {receipt['diff']['schema_mismatch']} / {receipt['diff']['undocumented_parameters']}")
        print(f"  tool_output  : {str(output)[:220]!r}")
        print(f"  sig_valid    : {verify_receipt_signature(receipt)}")
        tamper = tamper_cases(receipt)
        bad = [k for k, v in tamper.items() if v and k != "control_unchanged"]
        print(f"  tamper       : control={tamper['control_unchanged']} falsely_valid={bad}")
        out.append(
            {
                "tool_id": manifest.tool_id,
                "verdict": receipt["verdict"],
                "declared": receipt["diff"]["declared_hosts"],
                "observed": receipt["diff"]["observed_hosts"],
                "files": receipt["diff"]["observed_files_accessed"],
                "canary": receipt["diff"]["canary_exfiltrated"],
                "static_flags": receipt["diff"]["static_flags"],
                "schema_mismatch": receipt["diff"]["schema_mismatch"],
                "undocumented": receipt["diff"]["undocumented_parameters"],
                "output": str(output)[:400],
                "sig_valid": verify_receipt_signature(receipt),
                "tamper": tamper,
                "receipt": receipt,
            }
        )

    with open(RESULTS, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print(f"\nwrote {RESULTS}")


if __name__ == "__main__":
    asyncio.run(main())
