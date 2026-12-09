from __future__ import annotations

import io
import tarfile
from pathlib import Path

import httpx
import pytest

from update_gate.fetcher import fetch_npm_versions, fetch_pypi_versions


def _make_tgz(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, content in files.items():
            raw = content.encode("utf-8")
            info = tarfile.TarInfo(name=f"package/{name}")
            info.size = len(raw)
            tf.addfile(info, io.BytesIO(raw))
    return buf.getvalue()


@pytest.mark.asyncio
async def test_npm_fetcher_unpacks_versions_and_flags_provenance_regression(
    tmp_path: Path,
) -> None:
    tgz_a = _make_tgz({"index.js": "export const v = 1;\n"})
    tgz_b = _make_tgz({"index.js": "export const v = 2;\n"})

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/demo-mcp":
            return httpx.Response(
                200,
                json={
                    "versions": {
                        "1.0.0": {
                            "dist": {
                                "tarball": "https://registry.npmjs.org/demo-mcp/-/demo-mcp-1.0.0.tgz",
                                "attestations": {"url": "https://registry.npmjs.org/att/1"},
                            }
                        },
                        "1.0.1": {
                            "dist": {
                                "tarball": "https://registry.npmjs.org/demo-mcp/-/demo-mcp-1.0.1.tgz",
                            }
                        },
                    }
                },
            )
        if request.url.path.endswith("1.0.0.tgz"):
            return httpx.Response(200, content=tgz_a)
        if request.url.path.endswith("1.0.1.tgz"):
            return httpx.Response(200, content=tgz_b)
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        pair = await fetch_npm_versions("demo-mcp", "1.0.0", "1.0.1", tmp_path, http_client=client)

    assert pair.provenance_regression is True
    assert (pair.dir_a / "index.js").read_text(encoding="utf-8") == "export const v = 1;\n"
    assert (pair.dir_b / "index.js").read_text(encoding="utf-8") == "export const v = 2;\n"


@pytest.mark.asyncio
async def test_pypi_fetcher_unpacks_versions(tmp_path: Path) -> None:
    tgz_a = _make_tgz({"mod.py": "V = 1\n"})
    tgz_b = _make_tgz({"mod.py": "V = 2\n"})

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/pypi/demo-py/json":
            return httpx.Response(
                200,
                json={
                    "releases": {
                        "0.1.0": [{"packagetype": "sdist", "url": "https://files.pythonhosted.org/a.tar.gz"}],
                        "0.2.0": [{"packagetype": "sdist", "url": "https://files.pythonhosted.org/b.tar.gz"}],
                    }
                },
            )
        if request.url.path == "/a.tar.gz":
            return httpx.Response(200, content=tgz_a)
        if request.url.path == "/b.tar.gz":
            return httpx.Response(200, content=tgz_b)
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        pair = await fetch_pypi_versions("demo-py", "0.1.0", "0.2.0", tmp_path, http_client=client)

    assert pair.provenance_regression is False
    assert (pair.dir_a / "mod.py").read_text(encoding="utf-8") == "V = 1\n"
    assert (pair.dir_b / "mod.py").read_text(encoding="utf-8") == "V = 2\n"
