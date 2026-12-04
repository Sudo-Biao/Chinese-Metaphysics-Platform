"""Opt-in, offline import of a reviewed electronic witness plus whole-volume TXT.

Not a generic promotion switch: every byte is pinned in pinned_ziwei.py. All
three revisions must validate before any write. Research manifests stay false;
their original OCR/review policy is never altered. No downloads at server start.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

from .book_library import BookLibrary, DEFAULT_DATABASE, ROOT
from .pinned_ziwei import EDITION, REVISION, LABEL, NOTE, PINS, projection, source_url
from .research_library import ResearchTextLibrary


def import_edition(library, research=None, export_root=None):
    research = research or ResearchTextLibrary()
    prepared = []
    for key, pin in PINS.items():
        info, _ = research._load(pin['source_id'])
        raw = (research.root / pin['source_id'] / 'source.html').read_bytes()
        body, metadata = projection(key, raw)
        if info['revision_id'] != pin['revision_id'] or info['raw_sha256'] != pin['raw_sha256']:
            raise ValueError('待校归档与已核电子版本不一致')
        prepared.append((key, raw, body, metadata))
    # Never overwrite manually changed/previously corrupted imported records.
    if library.available():
        from .book_library import verify_unit_record
        with library.db.connect() as conn:
            for row in conn.execute('SELECT * FROM book_units WHERE edition_id=?', (EDITION,)):
                verify_unit_record(row)
    if export_root:
        export_root = Path(export_root)
        for key, _, body, _ in prepared:
            target = export_root / key
            if target.exists() and target.read_bytes() != body.encode():
                raise ValueError('已有整卷TXT不同，停止覆盖')
    library.db.initialize()
    with library.db.connect() as conn:
        exists = conn.execute('SELECT 1 FROM works WHERE id=?', ('ziwei-quanshu',)).fetchone()
    if not exists:
        library.db.upsert_work({'id': 'ziwei-quanshu', 'title': '紫微斗数全书', 'domains': ['ziwei'],
                               'canonicality': 'module_reference'})
    attribution = '古代原作及中文维基文库贡献者；逐卷固定修订与来源保留，电子整理依CC BY-SA 4.0共享。'
    manifest = {'edition_id': EDITION, 'source_revision': REVISION,
        'expected_units': [{'key': key, 'title': pin['title']} for key, pin in PINS.items()],
        'inventory_reviewed': True, 'inventory_basis': '三个固定电子卷页；20、13、20个完整三级题头，共53篇，卷一诸星问答37个四级小节。',
        'known_gaps': ['只核三卷电子传本；七卷古刻的卷次、图式、讹脱及对应关系尚未校核，不称古刻全本。'],
        'domains': ['ziwei'], 'global_core': False, 'license': 'CC BY-SA 4.0',
        'license_url': 'https://creativecommons.org/licenses/by-sa/4.0/',
        'license_evidence': [source_url(key) for key in PINS], 'rights_verified': True,
        'attribution': attribution, 'edition_scope': LABEL, 'collation_status': 'not_collated_against_scans',
        'registered_electronic_text_complete': True, 'ancient_edition_complete': False,
        'context_prefer_sections': True, 'minimum_chapter_budget': 24000,
        'text_status_note': NOTE, 'algorithm_verified': False,
        'source_revisions': {key: pin['revision_id'] for key, pin in PINS.items()}}
    library.db.upsert_edition({'id': EDITION, 'work_id': 'ziwei-quanshu', 'label': LABEL,
        'source_url': source_url('juan-1.txt'), 'source_kind': 'wikisource_pinned_electronic_witness',
        'rights': attribution, 'verification_status': 'electronic_text_integrity_checked_scan_collation_pending',
        'bibliographic_note': NOTE})
    library.register(manifest)
    for key, raw, body, metadata in prepared:
        library.put_unit(EDITION, key, raw_text=raw.decode('utf-8'), text=body,
                         source_url=source_url(key), revision=REVISION, metadata=metadata)
    if export_root:
        export_root.mkdir(parents=True, exist_ok=True)
        for key, _, body, _ in prepared:
            (export_root / key).write_bytes(body.encode('utf-8'))
        (export_root / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return {'edition_id': EDITION, 'volumes': len(prepared), 'chapters': 53,
            'characters': sum(len(row[2]) for row in prepared),
            'registered_electronic_text_complete': True, 'ancient_edition_complete': False,
            'collation_complete': False, 'algorithm_verified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, default=DEFAULT_DATABASE)
    args = parser.parse_args()
    if args.database.exists():
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup = args.database.with_name('classics.before-pinned-ziwei-' + stamp + '.sqlite3')
        with sqlite3.connect(args.database) as src, sqlite3.connect(backup) as dst:
            src.backup(dst)
    library = BookLibrary(args.database)
    result = import_edition(library, export_root=args.database.parent / 'books' / EDITION)
    result['integrity_failures'] = library.validate()
    print(json.dumps(result, ensure_ascii=False))
    if result['integrity_failures']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
