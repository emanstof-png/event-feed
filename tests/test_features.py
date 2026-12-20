"""Keeps FEATURES.md in step with SPEC.md.

Every requirement ID in SPEC.md has exactly one line in FEATURES.md, no extra IDs,
and every stage is one of the allowed words.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGES = {"NOT BUILT", "BUILT", "TESTED", "ROLLED OUT", "LIVE"}
ROW = re.compile(r"^\|\s*([OW]\d+)\s*\|(.*)\|\s*$")


def spec_ids():
    ids = []
    for line in (ROOT / "SPEC.md").read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            ids.append(m.group(1))
    return ids


def feature_rows():
    rows = []
    for line in (ROOT / "FEATURES.md").read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            stage = m.group(2).rsplit("|", 1)[-1].strip()
            rows.append((m.group(1), stage))
    return rows


def test_spec_has_requirements():
    assert spec_ids(), "no requirement rows found in SPEC.md"


def test_each_spec_id_has_one_feature_line():
    ids = spec_ids()
    feats = [i for i, _ in feature_rows()]
    assert sorted(feats) == sorted(ids), (
        f"missing in FEATURES.md: {sorted(set(ids) - set(feats))}; "
        f"extra in FEATURES.md: {sorted(set(feats) - set(ids))}; "
        f"duplicates: {sorted({i for i in feats if feats.count(i) > 1})}"
    )


def test_stage_words_are_allowed():
    bad = [(i, s) for i, s in feature_rows() if s not in STAGES]
    assert not bad, f"stage not one of {sorted(STAGES)}: {bad}"
