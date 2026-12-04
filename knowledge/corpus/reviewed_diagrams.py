"""Hash-pinned diagram transcription, independent of algorithm-generated charts."""
import hashlib
import json
from pathlib import Path

MANIFEST_SHA256 = "fa89267a9358aea3597ec223d5e28b8597fd35b60c2ebd8b858f65fec5ba7143"


def checked_diagrams(section_id, source_sha256):
    if section_id != 'xieji-qimen-commentary-1741':
        return None
    raw = Path(__file__).with_name('reviewed_qimen_diagrams.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError('附图转录变更，须重新核对影印')
    data = json.loads(raw)
    if data['section_id'] != section_id or data['source_sha256'] != source_sha256:
        raise ValueError('附图底本与正文不一致')
    # Source PDF bytes are checked by checked_section before this function.
    return {**data, 'transcription_sha256': MANIFEST_SHA256}
