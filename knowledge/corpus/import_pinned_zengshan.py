"""Validate a specifically pinned public download, preserve it and import TXT.

Does not download arbitrary URLs or change algorithms. Modern additions stay
outside book_units and the RAG index. The original 1925 scan/OCR is untouched.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

from .book_library import BookLibrary, DEFAULT_DATABASE, verify_unit_record
from .pinned_zengshan import EDITION, REVISION, LABEL, NOTE, PINS, RAW_SHA256, SOURCE_URL, project_document, projection


def import_edition(library, source_path, export_root):
    raw = Path(source_path).read_bytes()
    bodies, editorial = project_document(raw)
    export_root = Path(export_root)
    outputs = {'source.html': raw, 'modern-editorial-not-evidence.txt': editorial.encode(),
               **{key: body.encode() for key, body in bodies.items()}}
    for name, encoded in outputs.items():
        path = export_root / name
        if path.exists() and path.read_bytes() != encoded:
            raise ValueError('已有归档不同，保留原件并停止覆盖')
    if library.available():
        with library.db.connect() as conn:
            for row in conn.execute('SELECT * FROM book_units WHERE edition_id=?', (EDITION,)):
                verify_unit_record(row)
    library.db.initialize()
    with library.db.connect() as conn:
        exists = conn.execute('SELECT 1 FROM works WHERE id=?', ('zengshan-buyi',)).fetchone()
    if not exists:
        library.db.upsert_work({'id': 'zengshan-buyi', 'title': '增删卜易', 'domains': ['liuyao'], 'canonicality': 'module_reference'})
    attribution = '原著及中文维基文库贡献者；固定修订2572918，电子转录依CC BY-SA 4.0保留署名、修改说明与同方式共享。'
    manifest = {'edition_id': EDITION, 'source_revision': REVISION,
        'expected_units': [{'key': k, 'title': p[0]} for k,p in PINS.items()],
        'inventory_reviewed': True, 'inventory_basis': '固定电子页面：古序及卷一至四全部连续正文；不以文件数冒充原刊卷数。',
        'known_gaps': ['电子本自述未经仔细校对，卦例与原刊目录尚未逐页对勘，不与1925六卷影印混为同版。'],
        'domains': ['liuyao'], 'global_core': False, 'edition_scope': LABEL,
        'license': 'CC BY-SA 4.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/4.0/',
        'license_evidence': [SOURCE_URL], 'rights_verified': True, 'attribution': attribution,
        'collation_status': 'not_collated_against_scans', 'text_status_note': NOTE,
        'registered_electronic_text_complete': True, 'ancient_edition_complete': False, 'algorithm_verified': False,
        'context_prefer_sections': True, 'minimum_chapter_budget': 18000, 'source_raw_sha256': RAW_SHA256}
    library.db.upsert_edition({'id': EDITION, 'work_id': 'zengshan-buyi', 'label': LABEL,
        'source_url': SOURCE_URL, 'source_kind': 'wikisource_pinned_electronic_witness', 'rights': attribution,
        'verification_status': 'electronic_text_integrity_checked_scan_collation_pending', 'bibliographic_note': NOTE})
    library.register(manifest)
    for key in PINS:
        body, metadata = projection(key, raw)
        library.put_unit(EDITION, key, raw_text=raw.decode(), text=body, source_url=SOURCE_URL,
                         revision=REVISION, metadata=metadata)
    export_root.mkdir(parents=True, exist_ok=True)
    for name, encoded in outputs.items():
        (export_root / name).write_bytes(encoded)
    (export_root / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return {'edition_id': EDITION, 'volumes': 4, 'prefaces': 1,
        'characters': sum(map(len, bodies.values())), 'editorial_characters_not_evidence': len(editorial),
        'bounded_method_chapters': sum(len(projection(k, raw)[1]['sections']) for k in PINS),
        'registered_electronic_text_complete': True, 'ancient_edition_complete': False, 'collation_complete': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--database', type=Path, default=DEFAULT_DATABASE)
    args = parser.parse_args()
    # Reject wrong downloaded bytes before even making a database backup.
    project_document(args.source.read_bytes())
    if args.database.exists():
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup = args.database.with_name('classics.before-pinned-zengshan-' + stamp + '.sqlite3')
        with sqlite3.connect(args.database) as src, sqlite3.connect(backup) as dst:
            src.backup(dst)
    library = BookLibrary(args.database)
    result = import_edition(library, args.source, args.database.parent / 'books' / EDITION)
    result['integrity_failures'] = library.validate()
    print(json.dumps(result, ensure_ascii=False))
    if result['integrity_failures']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
