"""W3: Requests name us truthfully. No disguised requests.
Check: no request in the run path sets a browser name.
The run path is fetch.py and readers/*.py. No network: requests and curl_cffi are replaced by recorders
(curl_cffi is not installed in the check, so a stand-in module is put in sys.modules for the test)."""
import re
import sys
import types
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parent.parent.parent
RUN_PATH = [ROOT / "fetch.py"] + sorted((ROOT / "readers").glob("*.py"))
BROWSER_WORDS = re.compile(r"Mozilla|AppleWebKit|Chrome|Safari|Firefox|Edg/|Edge/", re.I)


class Resp:
    status_code = 200
    text = ""
    content = b""

    def raise_for_status(self):
        pass


@pytest.mark.parametrize("curl_cffi_installed", [True, False], ids=["curl_cffi present", "curl_cffi absent"])
def test_requests_sent_by_the_readers_name_no_browser(monkeypatch, curl_cffi_installed):
    sent = []   # one entry per outgoing request: (who sent it, headers, other keyword options)

    def recorder(who):
        def send(url, **kw):
            sent.append((who, dict(kw.get("headers") or {}), kw))
            return Resp()
        return send

    monkeypatch.setattr(requests, "get", recorder("requests.get"))
    monkeypatch.setattr(requests, "post", recorder("requests.post"))
    if curl_cffi_installed:
        pkg, sub = types.ModuleType("curl_cffi"), types.ModuleType("curl_cffi.requests")
        sub.get, sub.post = recorder("curl_cffi.get"), recorder("curl_cffi.post")
        pkg.requests = sub
        monkeypatch.setitem(sys.modules, "curl_cffi", pkg)
        monkeypatch.setitem(sys.modules, "curl_cffi.requests", sub)
    else:
        monkeypatch.setitem(sys.modules, "curl_cffi", None)   # import raises ImportError

    from readers import common
    common.get("https://example.org/a")
    common.get("https://example.org/a", headers={"Accept": "text/calendar"})
    common.request("https://example.org/b", "GET")
    common.request("https://example.org/b", "POST", data="a=1&b=2")
    common.request("https://example.org/b", "POST", multipart={"a": "1"})

    assert sent, "no request was captured"
    problems = []
    for who, headers, kw in sent:
        if "impersonate" in kw:
            problems.append(f"{who} sets impersonate={kw['impersonate']!r}")
        for name, value in headers.items():
            if BROWSER_WORDS.search(str(value)):
                problems.append(f"{who} sends {name}: {value[:60]}")
    assert not problems, "disguised requests: " + "; ".join(sorted(set(problems)))


def test_run_path_source_has_no_browser_disguise():
    banned = [
        (re.compile(r"""["'][^"'\n]*(Mozilla/|AppleWebKit|Chrome/|Safari/|Firefox/|Edg/)[^"'\n]*["']"""), "browser-style User-Agent text"),
        (re.compile(r"\bimpersonate\s*="), "curl_cffi impersonate="),
        (re.compile(r"\bStealthy\w*"), "stealth browser (Scrapling Stealthy*)"),
    ]
    found = []
    for path in RUN_PATH:
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for rx, what in banned:
                if rx.search(line):
                    found.append(f"{path.relative_to(ROOT)}:{n} {what}")
    assert not found, "disguise in the run path:\n" + "\n".join(found)
