"""Independently pinned *text* witnesses for releases without archived webpages."""
import hashlib
import json

from . import pinned_zengshan as zeng, pinned_ziwei as zi

# SHA-256 of the electronic witness's original projection metadata, including
# all headings/offsets. Generated only after checking the original fixed HTML.
METADATA = {
    zi.EDITION: {
        "juan-1.txt": "1bc3ab10f1ce90a4dcb375c4c933c2c462280dd13b4b6028ac75c67c58e39ca9",
        "juan-2.txt": "240ac33ca799f075d2a1ca6d25a296c23c2d8e24d77290b8ed09f0a10af19588",
        "juan-3.txt": "e93aa54c599e3d2e91ee89ca5b739d02c8122202e233de7e95904e1ecfb41a98"},
    zeng.EDITION: {
        "preface.txt": "4b77cb2fd52578ed49c57371baf6ae513c4fddad78ed7603bff5461ad023e192",
        "juan-1.txt": "db7d8dbd65720d5ac9b0fc20b4ec30a74796cf541838c4280ec4c182f17538a1",
        "juan-2.txt": "c373d033836ceacf9d01ffaade3c3b03c16f3a3f3224a14410cd949e65707c53",
        "juan-3.txt": "d5709acbd110b5eebe18d50c36704e7e719d063c98df70c59408f766c974aca3",
        "juan-4.txt": "4b77cb2fd52578ed49c57371baf6ae513c4fddad78ed7603bff5461ad023e192"},
}


def verify_text_witness(row, meta):
    edition, key = row["edition_id"], row["unit_key"]
    if key not in METADATA.get(edition, {}):
        raise ValueError("不支持此卷的纯文字见证")
    body = row["text_original"]
    notes = dict(meta)
    source_hash = notes.pop("archived_html_sha256")
    canonical = json.dumps(notes, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if edition == zi.EDITION:
        expected_source, url = zi.PINS[key]["raw_sha256"], zi.source_url(key)
        sections = zi.sections_for_text(key, row["revision"], body)
    else:
        expected_source, url = zeng.RAW_SHA256, zeng.SOURCE_URL
        sections = zeng.sections_for_text(key, row["revision"], body)
    if (row["raw_text"] != body or source_hash != expected_source or row["source_url"] != url
            or hashlib.sha256(canonical).hexdigest() != METADATA[edition][key] or notes["sections"] != sections):
        raise ValueError("纯文字正文、篇界或底本来源不一致")
