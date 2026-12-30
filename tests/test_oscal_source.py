"""Check catalogue provenance and cache behaviour without live requests."""
import hashlib
import importlib
import io
import re

import pytest


builder = importlib.import_module("build-data")


def test_source_is_immutable(nist_catalog):
    assert re.fullmatch(r"[0-9a-f]{40}", builder.OSCAL_REVISION)
    assert f"/{builder.OSCAL_REVISION}/" in builder.OSCAL_URL
    assert nist_catalog["source"]["url"] == builder.OSCAL_URL


def test_corrupt_cache_stops_build(tmp_path, monkeypatch):
    cache = tmp_path / "catalog.json"
    cache.write_bytes(b"{}")
    monkeypatch.setattr(builder, "OSCAL_CACHE", cache)
    with pytest.raises(SystemExit, match="OSCAL checksum mismatch"):
        builder.fetch_oscal(force=False)


def test_bad_refresh_preserves_good_cache(tmp_path, monkeypatch):
    cache = tmp_path / "catalog.json"
    good = b'{"catalog": {}}'
    cache.write_bytes(good)
    monkeypatch.setattr(builder, "OSCAL_CACHE", cache)
    monkeypatch.setattr(builder, "OSCAL_SHA256", hashlib.sha256(good).hexdigest())
    monkeypatch.setattr(
        builder.urllib.request, "urlopen", lambda req, timeout: io.BytesIO(b"{}")
    )
    with pytest.raises(SystemExit, match="OSCAL checksum mismatch"):
        builder.fetch_oscal(force=True)
    assert builder.fetch_oscal(force=False) == {"catalog": {}}
