"""M2: editing from the words. The transcript decides the picture, so a removed word is a removed cut."""
import json

import pytest

from o1montage import timeline as T
from o1montage import transcript as TR

WORDS = [
    {"w": "في", "start": 0.00, "end": 0.30, "conf": 0.92},
    {"w": "سورة", "start": 0.32, "end": 0.70, "conf": 0.88},
    {"w": "الكهف", "start": 0.72, "end": 1.20, "conf": 0.41},
    {"w": "قصّة", "start": 1.60, "end": 1.95, "conf": 0.90},
    {"w": "فتية", "start": 1.97, "end": 2.40, "conf": 0.77},
]


def words_file(tmp_path, words=WORDS):
    p = tmp_path / "clip.review.words.json"
    p.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    return p


def test_load_normalises_and_reads_the_text_direction(tmp_path):
    t = TR.load(words_file(tmp_path))
    assert [w["w"] for w in t["words"]] == ["في", "سورة", "الكهف", "قصّة", "فتية"]
    assert [w["i"] for w in t["words"]] == [0, 1, 2, 3, 4]
    assert t["rtl"] is True


def test_removing_a_word_removes_its_time(tmp_path):
    t = TR.load(words_file(tmp_path))
    both = TR.spans(t["words"])
    after = TR.spans(t["words"], drop=[2])
    assert len(both) == 2 and len(after) == 2
    assert after[0][1] < both[0][1] + 1e-9          # the first piece now ends before the removed word
    assert "الكهف" not in TR.text(t["words"], drop=[2])
    assert "الكهف" in TR.text(t["words"])


def test_unsure_words_are_flagged_until_someone_reads_them(tmp_path):
    t = TR.load(words_file(tmp_path))
    assert [w["w"] for w in TR.unsure(t["words"])] == ["الكهف"]
    assert TR.unsure(t["words"], drop=[2]) == []


def test_the_document_is_a_valid_timeline_of_the_kept_words(tmp_path):
    t = TR.load(words_file(tmp_path))
    doc = TR.document(t["words"], str(tmp_path / "clip.mp4"), drop=[2], dur=3.0)
    assert T.check(doc) == []
    assert doc["media"] and len(doc["clips"]) == 4        # two pieces on V1 and the same on A1
    total = T.duration(doc)
    keep = sum(b - a for a, b in TR.spans(t["words"], drop=[2]))
    assert total == pytest.approx(keep, abs=0.02)
    assert [c["track"] for c in doc["clips"]].count("V1") == 2


def test_srt_is_the_reviewed_text_and_is_written_next_to_the_media(tmp_path):
    t = TR.load(words_file(tmp_path))
    srt = TR.srt(t["words"], drop=[2])
    assert "الكهف" not in srt and "سورة" in srt
    assert "-->" in srt and ",000" in srt
    out = TR.write_reviewed_srt(t["words"], tmp_path / "clip.mp4", drop=[2])
    assert out.name == "clip.reviewed.srt" and out.read_text(encoding="utf-8") == srt
