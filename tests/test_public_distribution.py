"""Offline checks; temporary accounts live exclusively under pytest's tmp_path."""
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import sqlite3

import pytest

from knowledge.corpus import portable_texts
from knowledge.corpus.book_library import verify_unit_record
from knowledge.corpus.public_seed import ensure_public_corpus, ROOT


def test_restore_and_compare_every_unit(tmp_path):
    target = tmp_path / "search.sqlite"
    assert ensure_public_corpus(database=target)
    assert not ensure_public_corpus(database=target)
    with sqlite3.connect(target) as connection:
        connection.row_factory = sqlite3.Row
        books = connection.execute("SELECT * FROM book_units").fetchall()
        counts = json.loads((ROOT / "public_seed/manifest.json").read_text("utf-8"))["counts"]
        assert len(books) == counts["book_units"] > 0
        for row in books:
            verify_unit_record(row)
            assert "<!doctype html" not in row["raw_text"].lower()
            if "archived_html_sha256" in row["source_metadata_json"]:
                changed = dict(row)
                changed["source_url"] = "https://example.invalid/"
                with pytest.raises(ValueError):
                    verify_unit_record(changed)
        assert not connection.execute("PRAGMA foreign_key_check").fetchall()


def test_corrupt_text_seed_is_never_published(tmp_path):
    seed = ROOT / "public_seed"
    index = json.loads((seed / "manifest.json").read_text("utf-8"))
    new = tmp_path / "seed"
    new.mkdir()
    index["parts"][0]["sha256"] = "0" * 64
    (new / "manifest.json").write_text(json.dumps(index), encoding="utf-8")
    shutil.copyfile(seed / index["parts"][0]["file"], new / index["parts"][0]["file"])
    target = tmp_path / "untrusted.sqlite"
    with pytest.raises(ValueError):
        ensure_public_corpus(new, target)
    assert not target.exists()


def test_all_portable_books_readable():
    items = portable_texts.catalog()
    assert {i["kind"] for i in items} == {"ocr", "research"}
    for item in items:
        assert hashlib.sha256(portable_texts.read(item["id"], True)).hexdigest() == item["text_sha256"]
        pages = portable_texts.read(item["id"])
        assert pages and all(isinstance(p["text"], str) and p["page"] > 0 for p in pages)
    with pytest.raises(KeyError):
        portable_texts.read("../invalid")


def test_each_registered_scan_has_every_page_in_the_public_text_reader():
    sources = json.loads((ROOT / "scan_sources.json").read_bytes())["sources"]
    expected = {(s["id"], f["key"]): f["pages"] for s in sources for f in s["files"]}
    seen = set()
    for item in portable_texts.catalog():
        if item["kind"] != "ocr":
            continue
        sid, key, _ = item["directory"].split("/")
        assert (sid, key) in expected and (sid, key) not in seen
        pages = portable_texts.read(item["id"])
        assert [p["page"] for p in pages] == list(range(1, expected[sid, key] + 1))
        seen.add((sid, key))
    assert seen == set(expected)


def test_missed_title_readable_as_separate_witness_not_raw_ocr():
    item = next(i for i in portable_texts.catalog() if i["directory"].startswith("yuanhai-ziping-1926/volume-2/"))
    page = portable_texts.read(item["id"])[0]
    assert page["page"] == 1 and page["text"] == ""
    assert page["witness_readings"] == ["子平真詮"] and page["review_notes"]
    assert "子平真詮" in (ROOT / "data/transcriptions/原页目视补录.txt").read_text("utf-8")


def test_reviewed_chapters_retained_without_local_scans():
    from knowledge.corpus.reviewed_sections import catalog, checked_section
    for section in catalog()["sections"]:
        result = checked_section(section["id"])
        assert result["context_original"] == section["text"]
        assert result["local_scan_available"] is False and result["scan_href"] is None
        assert not result["expert_review"] and not result["book_collation_complete"]


def test_login_library_and_download_in_isolation(monkeypatch, tmp_path):
    monkeypatch.setenv("BAGUA_USERDATA_DIR", str(tmp_path / "accounts"))
    monkeypatch.setenv("DEEPSEEK_API_KEY", "")
    from core import user_db
    monkeypatch.setattr(user_db, "USERDATA_DIR", str(tmp_path / "accounts"))
    monkeypatch.setattr(user_db, "DB_PATH", str(tmp_path / "accounts" / "users.db"))
    from main import app
    from fastapi.testclient import TestClient
    with TestClient(app) as client:
        base = "/api/v1/knowledge/corpus"
        assert client.get("/health").status_code == 200
        assert client.get(base + "/books").status_code == 401
        account = {"username": "test_" + secrets.token_hex(5), "password": secrets.token_urlsafe(19)}
        assert client.post("/api/v1/user/register", json=account).status_code == 200
        login = client.post("/api/v1/user/login", json=account)
        assert login.status_code == 200
        client.headers["X-User-Token"] = login.json()["data"]["token"]
        assert client.get(base + "/books").json()["data"]
        for edition, unit in [("zhouyi-kanripo-kr1a0001", "KR1a0001_001.txt"),
                              ("ziwei-quanshu-wikisource-three-juan-20261117", "juan-1.txt"),
                              ("zengshan-buyi-wikisource-2572918", "juan-1.txt")]:
            assert client.get(f"{base}/books/{edition}/units/{unit}").json()["data"]["text_original"]
        assert client.get(base + "/book-search", params={"keyword": "乾"}).status_code == 200
        items = client.get(base + "/portable-texts").json()["data"]
        for kind in ("ocr", "research"):
            item = next(i for i in items if i["kind"] == kind)
            endpoint = base + "/portable-texts/" + item["id"]
            assert client.get(endpoint).json()["data"]
            response = client.get(endpoint, params={"download": "true"})
            assert response.status_code == 200 and response.headers["content-type"].startswith("text/plain")
            assert response.content == portable_texts.read(item["id"], True)
