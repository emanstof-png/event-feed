"""W11: Groups are read in parallel.
Check: a run uses more than one worker.
Runs fetch.main() on a test sources csv inside tmp_path, with a stand-in reader that records how many groups
are being read at the same moment. No network, no AI key, no Sheet; output files go to tmp_path."""
import importlib
import sys
import threading
import time


def run_main(monkeypatch, tmp_path, extra_args):
    monkeypatch.delenv("FEED_LIST", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)   # main() writes feed_test.csv, run_log.csv, feed_desc.csv in the working folder
    sys.modules.pop("fetch", None)
    fetch = importlib.import_module("fetch")

    lines = ["row,name,url,category,paused,method,feed_url"]
    lines += [f"{i},Group {i},https://example.org/{i},Talks,,rss,https://example.org/{i}.xml" for i in range(2, 10)]
    (tmp_path / "s.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    lock = threading.Lock()
    state = {"now": 0, "peak": 0, "reads": 0}

    def stand_in(src):
        with lock:
            state["now"] += 1
            state["reads"] += 1
            state["peak"] = max(state["peak"], state["now"])
        time.sleep(0.2)
        with lock:
            state["now"] -= 1
        return [], "EMPTY", ""

    monkeypatch.setattr(fetch, "run_source", stand_in)
    monkeypatch.setattr(sys, "argv", ["fetch.py", "--csv", "--sources-csv", str(tmp_path / "s.csv")] + extra_args)
    assert fetch.main() == 0
    return state


def test_a_run_reads_more_than_one_group_at_the_same_time(monkeypatch, tmp_path):
    state = run_main(monkeypatch, tmp_path, [])   # the default settings the weekly run uses
    assert state["reads"] == 8
    assert state["peak"] > 1, f"at most {state['peak']} group was being read at any moment"
