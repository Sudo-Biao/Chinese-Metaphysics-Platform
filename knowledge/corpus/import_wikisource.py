"""Import a public-domain work from Wikisource through the MediaWiki API.

This importer intentionally stores page/revision provenance and leaves text as
separate passages. It does not scrape third-party modern translations.
"""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
import re
import time
import urllib.parse
import urllib.request
import urllib.error
from pathlib import Path
from typing import Any

from knowledge.corpus.database import CorpusDatabase


API = "https://zh.wikisource.org/w/api.php"
USER_AGENT = "BaguaClassicsCorpus/1.0 (research corpus; contact via repository owner)"
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()


def _belongs_to_work(title: str, prefix: str) -> bool:
    """Accept only the work page and its slash-delimited subpages.

    MediaWiki ``allpages`` prefix search also returns unrelated or different
    edition titles such as ``周易會通`` and ``周易 (四部叢刊本)`` for the prefix
    ``周易``.  Mixing them into one edition would corrupt textual provenance.
    """
    return title == prefix or title.startswith(prefix + "/")


class _RenderedTextParser(HTMLParser):
    BLOCK_TAGS = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "blockquote"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.ignored_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in ("style", "script"):
            self.ignored_depth += 1
        elif tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("style", "script") and self.ignored_depth:
            self.ignored_depth -= 1
        elif tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.ignored_depth:
            self.parts.append(data)

    def text(self) -> str:
        return re.sub(r"\n[ \t]*\n+", "\n\n", "".join(self.parts)).strip()


def _rendered_html_to_text(source: str) -> str:
    parser = _RenderedTextParser()
    parser.feed(source)
    return parser.text()


def _request(params: dict[str, Any], retries: int = 4) -> dict[str, Any]:
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": 2})
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 502, 503, 504) or attempt >= retries:
                raise
            retry_after = exc.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else min(5 * (2 ** attempt), 40)
            time.sleep(delay)
    raise RuntimeError("unreachable")


def list_pages(prefix: str, max_pages: int) -> list[str]:
    pages: list[str] = []
    continuation: str | None = None
    while len(pages) < max_pages:
        params: dict[str, Any] = {
            "action": "query", "list": "allpages", "apprefix": prefix,
            "apnamespace": 0, "aplimit": min(100, max_pages - len(pages)),
        }
        if continuation:
            params["apcontinue"] = continuation
        payload = _request(params)
        pages.extend(
            item["title"] for item in payload["query"]["allpages"]
            if _belongs_to_work(item["title"], prefix)
        )
        continuation = payload.get("continue", {}).get("apcontinue")
        if not continuation:
            break
    if prefix not in pages:
        pages.insert(0, prefix)
    return pages[:max_pages]


def fetch_page(title: str) -> tuple[str, int | None, str | None]:
    payload = _request({
        "action": "query", "prop": "extracts|revisions", "titles": title,
        "explaintext": 1, "redirects": 1, "rvprop": "ids|timestamp",
    })
    page = payload["query"]["pages"][0]
    revision = (page.get("revisions") or [{}])[0]
    extract = page.get("extract", "")
    if not extract.strip():
        rendered = _request({"action": "parse", "page": title, "prop": "text|revid"})["parse"]
        extract = _rendered_html_to_text(rendered.get("text", ""))
        revision["revid"] = rendered.get("revid", revision.get("revid"))
    return extract, revision.get("revid"), revision.get("timestamp")


def _split_long_block(block: str, max_chars: int = 800) -> list[str]:
    """Split at existing punctuation without rewriting a source character."""
    sentences = [part for part in re.split(r"(?<=[。！？；])", block) if part]
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if current and len(current) + len(sentence) > max_chars:
            chunks.append(current)
            current = sentence
        else:
            current += sentence
    if current:
        chunks.append(current)
    return chunks


def split_passages(
    text: str, *, page_title: str, revid: int | None, source_document_id: str,
    max_chars: int = 800,
) -> list[dict[str, Any]]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Force rendered wiki headings onto independent blocks.  They are useful
    # locators but are editorial interface text, not part of a classical quote.
    text = re.sub(r"(?m)^([ \t]*=+.*?=+[ \t]*)$", r"\n\n\1\n\n", text)
    blocks = [block.strip() for block in re.split(r"\n\s*\n+", text)]
    result = []
    current_section: str | None = None
    for block in blocks:
        if not block:
            continue
        if len(block) <= 40 and not re.search(r"[。！？；]", block):
            current_section = block.strip("= ")
            continue
        for chunk in _split_long_block(block, max_chars=max_chars):
            result.append({
                "source_document_id": source_document_id,
                "chapter": page_title,
                "section": current_section,
                "text_original": chunk,
                "editorial_note": f"Wikisource page={page_title}; revid={revid or 'unknown'}",
            })
    return result


def import_work(
    database: Path, edition_id: str, title_prefix: str, max_pages: int,
    delay: float, refresh_existing: bool = False,
) -> dict[str, int]:
    db = CorpusDatabase(database)
    db.initialize()
    inserted = 0
    fetched = 0
    skipped = 0
    empty = 0
    with db.connect() as conn:
        existing_urls = {
            row[0] for row in conn.execute(
                """SELECT source_url FROM source_documents
                   WHERE edition_id=? AND content_sha256<>?""",
                (edition_id, EMPTY_SHA256),
            )
        }
    for title in list_pages(title_prefix, max_pages):
        page_url = "https://zh.wikisource.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
        if not refresh_existing and page_url in existing_urls:
            skipped += 1
            continue
        text, revid, timestamp = fetch_page(title)
        fetched += 1
        if not text.strip():
            empty += 1
            if delay:
                time.sleep(delay)
            continue
        document_id = "wikisource-" + hashlib.sha256(
            f"{edition_id}\0{title}\0{revid}".encode("utf-8")
        ).hexdigest()[:24]
        db.upsert_source_document({
            "id": document_id,
            "edition_id": edition_id,
            "source_url": page_url,
            "document_kind": "wikisource_rendered_plaintext_revision",
            "revision_id": str(revid) if revid is not None else None,
            "revision_timestamp": timestamp,
            "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "rights_verified": True,
        })
        inserted += db.replace_document_passages(
            edition_id,
            document_id,
            split_passages(
                text, page_title=title, revid=revid,
                source_document_id=document_id,
            ),
        )
        if delay:
            time.sleep(delay)
    return {
        "pages_fetched": fetched, "pages_skipped_existing": skipped,
        "pages_empty": empty, "passages_inserted": inserted, **db.stats(),
    }


def main() -> None:
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=root / "data" / "classics.sqlite3")
    parser.add_argument("--edition-id", required=True)
    parser.add_argument("--title-prefix", required=True)
    parser.add_argument("--max-pages", type=int, default=100)
    parser.add_argument("--delay", type=float, default=0.8)
    parser.add_argument("--refresh-existing", action="store_true")
    args = parser.parse_args()
    print(json.dumps(import_work(
        args.database, args.edition_id, args.title_prefix, args.max_pages,
        args.delay, args.refresh_existing,
    ), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
