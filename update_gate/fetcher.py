from __future__ import annotations

import io
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx


@dataclass
class FetchedPair:
    dir_a: Path
    dir_b: Path
    provenance_regression: bool = False


def _safe_extract_tar(raw_bytes: bytes, dest_dir: Path) -> None:
    dest_root = dest_dir.resolve()
    with tarfile.open(fileobj=io.BytesIO(raw_bytes), mode="r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            parts = Path(member.name).parts
            # Strip leading package/ or <pkg>-<ver>/ wrapper folder when present
            rel_parts = parts[1:] if len(parts) > 1 else parts
            target = (dest_root / Path(*rel_parts)).resolve()
            if not str(target).startswith(str(dest_root)):
                raise ValueError(f"Unsafe tar member path: {member.name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            extracted = tf.extractfile(member)
            if extracted is not None:
                target.write_bytes(extracted.read())


def _safe_extract_zip(raw_bytes: bytes, dest_dir: Path) -> None:
    dest_root = dest_dir.resolve()
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            target = (dest_root / info.filename).resolve()
            if not str(target).startswith(str(dest_root)):
                raise ValueError(f"Unsafe zip member path: {info.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info.filename))


async def _get_bytes(url: str, http_client: httpx.AsyncClient | None) -> bytes:
    if http_client is not None:
        resp = await http_client.get(url, timeout=15.0)
    else:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            resp = await client.get(url)
    resp.raise_for_status()
    return resp.content


async def _get_json(url: str, http_client: httpx.AsyncClient | None) -> dict[str, Any]:
    if http_client is not None:
        resp = await http_client.get(url, timeout=15.0)
    else:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            resp = await client.get(url)
    resp.raise_for_status()
    return resp.json()


async def fetch_npm_versions(
    package: str,
    from_version: str,
    to_version: str,
    dest_root: Path,
    http_client: httpx.AsyncClient | None = None,
) -> FetchedPair:
    """Fetch two npm package versions and detect attestation/provenance regression."""
    meta = await _get_json(f"https://registry.npmjs.org/{package}", http_client)
    versions = meta.get("versions", {})
    if from_version not in versions or to_version not in versions:
        raise ValueError(f"Requested npm versions {from_version}->{to_version} not found for {package}")

    dist_a = versions[from_version].get("dist", {})
    dist_b = versions[to_version].get("dist", {})
    provenance_regression = bool(dist_a.get("attestations")) and not bool(
        dist_b.get("attestations")
    )

    dir_a = dest_root / "a"
    dir_b = dest_root / "b"
    dir_a.mkdir(parents=True, exist_ok=True)
    dir_b.mkdir(parents=True, exist_ok=True)

    _safe_extract_tar(await _get_bytes(dist_a["tarball"], http_client), dir_a)
    _safe_extract_tar(await _get_bytes(dist_b["tarball"], http_client), dir_b)
    return FetchedPair(dir_a=dir_a, dir_b=dir_b, provenance_regression=provenance_regression)


async def fetch_pypi_versions(
    package: str,
    from_version: str,
    to_version: str,
    dest_root: Path,
    http_client: httpx.AsyncClient | None = None,
) -> FetchedPair:
    """Fetch two PyPI package versions and detect provenance/attestation regression."""
    meta = await _get_json(f"https://pypi.org/pypi/{package}/json", http_client)
    releases = meta.get("releases", {})
    files_a = releases.get(from_version, [])
    files_b = releases.get(to_version, [])
    if not files_a or not files_b:
        raise ValueError(f"Requested PyPI versions {from_version}->{to_version} not found for {package}")

    pick_a = next((f for f in files_a if f.get("packagetype") == "sdist"), files_a[0])
    pick_b = next((f for f in files_b if f.get("packagetype") == "sdist"), files_b[0])

    att_a = bool(pick_a.get("provenance"))
    att_b = bool(pick_b.get("provenance"))
    provenance_regression = att_a and not att_b

    dir_a = dest_root / "a"
    dir_b = dest_root / "b"
    dir_a.mkdir(parents=True, exist_ok=True)
    dir_b.mkdir(parents=True, exist_ok=True)

    for url, target_dir in ((pick_a["url"], dir_a), (pick_b["url"], dir_b)):
        raw = await _get_bytes(url, http_client)
        if url.endswith(".tar.gz") or url.endswith(".tgz"):
            _safe_extract_tar(raw, target_dir)
        else:
            _safe_extract_zip(raw, target_dir)

    return FetchedPair(dir_a=dir_a, dir_b=dir_b, provenance_regression=provenance_regression)
