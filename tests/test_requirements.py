"""The weekly job installs requirements.txt and nothing else. The readers use zoneinfo for Eastern time
(readers/common.py), and zoneinfo needs the tzdata package on a machine with no system zone files."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_requirements_list_tzdata():
    names = {line.split("=")[0].split(">")[0].split("<")[0].split("[")[0].strip().lower()
             for line in (ROOT / "requirements.txt").read_text().splitlines()
             if line.strip() and not line.startswith("#")}
    assert "tzdata" in names
