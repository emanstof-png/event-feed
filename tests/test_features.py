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


# ---- Stage words must agree with the requirement tests in tests/spec/ ----
import ast

# Requirements that read BUILT or higher but have no test yet. This set may only shrink.
# Their stage rests on earlier records, not on a test.
NO_TEST_YET = {"O5", "O6"}
SPEC_DIR = ROOT / "tests" / "spec"
OFF_SWITCH = re.compile(r"\bskip(if)?\s*\(|mark\.skip|importorskip|SkipTest|xfail", re.I)


def real_tests(path):
    """Names of test functions with a real body, in a file that has at least one assert."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    if not any(isinstance(x, ast.Assert) for x in ast.walk(tree)):
        return set()

    def has_body(fn):
        return any(not isinstance(st, ast.Pass)
                   and not (isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant)) for st in fn.body)
    return {n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_") and has_body(n)}


def expected_failures():
    f = SPEC_DIR / "expected_failures.txt"
    lines = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
    return [ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")]


def test_built_stage_needs_a_passing_test():
    """BUILT or higher needs tests/spec/test_<ID>.py with real tests and no expected failure.
    pytest runs that file, so every test in it must pass."""
    failing_ids = {e.split("::")[0][len("test_"):-len(".py")] for e in expected_failures()}
    problems = []
    for rid, stage in feature_rows():
        if stage == "NOT BUILT" or rid in NO_TEST_YET:
            continue
        f = SPEC_DIR / f"test_{rid}.py"
        if not f.exists() or not real_tests(f):
            problems.append(f"{rid} reads {stage} but tests/spec/test_{rid}.py has no real test")
        elif rid in failing_ids:
            problems.append(f"{rid} reads {stage} but has a test listed in expected_failures.txt")
    assert not problems, problems


def test_no_test_yet_list_is_current():
    stale = sorted(r for r in NO_TEST_YET if (SPEC_DIR / f"test_{r}.py").exists())
    assert not stale, f"these now have a test, remove them from NO_TEST_YET: {stale}"


def test_expected_failures_name_real_tests():
    bad = []
    for e in expected_failures():
        fname, _, tname = e.partition("::")
        f = SPEC_DIR / fname
        if not f.exists() or tname not in real_tests(f):
            bad.append(e)
    assert not bad, f"expected_failures.txt names tests that do not exist: {bad}"


def test_requirement_tests_cannot_switch_themselves_off():
    """A requirement test may not skip itself or mark itself as an expected failure.
    Only tests/spec/expected_failures.txt does that, where it shows in the pull request."""
    bad = [f.name for f in sorted(SPEC_DIR.glob("*.py")) if OFF_SWITCH.search(f.read_text(encoding="utf-8"))]
    assert not bad, f"remove skip / xfail from: {bad}"


def test_spec_folder_holds_only_requirement_tests():
    ids = set(spec_ids())
    allowed = {f"test_{i}.py" for i in ids} | {"expected_failures.txt"}
    odd = sorted(f.name for f in SPEC_DIR.iterdir() if f.is_file() and f.name not in allowed)
    assert not odd, f"tests/spec may hold only test_<ID>.py for an ID in SPEC.md, and expected_failures.txt: {odd}"
