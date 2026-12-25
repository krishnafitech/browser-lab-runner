"""The small service: right sources, no crash on odd requests, a clean log, and the lab uses the same file."""
import json
import os
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "apps" / "finance_desk"


def _load():
    os.environ["DESK_DATA"] = str(ROOT / "data")
    sys.path.insert(0, str(APP))
    before = os.getcwd()
    try:
        import server   # goes to the data folder first, then loads desk
    finally:
        os.chdir(before)
    return server.desk, server


desk, server = _load()


def test_answers_name_the_right_source():
    assert desk.answer("How far is Software of IT from budget?")["answer"].startswith("Software of IT is INR 2,319 thousand below")
    assert desk.answer("How much may a hotel cost in Mumbai?")["source"] == "P3"
    assert desk.answer("What is the wifi password?")["status"] == "declined"


def test_a_bad_plan_is_declined():
    for text in ("", "hello", "[]", "5", '{"tool": "post_entry"}', '{"tool": "gap", "center": "Slaes"}',
                 '{"tool": "gap", "center": "IT", "account": "Sofware"}', '{"tool": "gap", "center": ["IT"]}'):
        assert desk.answer("anything", plan=lambda q: text)["status"] == "declined", text


def test_no_request_brings_it_down():
    log = []
    for body in (b"", b"\xff\xfe", b"null", b"[]", b'{"question": null}', b'{"question": ""}',
                 json.dumps({"question": "x" * 301}).encode()):
        assert desk.handle(body, log)[0] == 400, body
    code, out = desk.handle(b'{"question": "hi"}', log, plan=lambda q: 1 / 0)
    assert code == 500 and "Zero" not in json.dumps(out) and log[-1]["failure"] == "ZeroDivisionError"


def test_log_is_masked():
    log = []
    desk.handle(b'{"question": "Pay 50100234567891 for asha@example.com, call 98450 12345"}', log)
    assert log[0]["question"] == "Pay [number] for [mail] call [number]"


def test_server_answers_over_http():
    s = server.serve(port=0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_address[1]}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def code_of(path, body=None):
        try:
            with opener.open(url + path, data=body, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())
    try:
        assert code_of("/health") == (200, {"status": "up"})
        assert code_of("/ask", b'{"question": "When is a taxi paid?"}')[1]["source"] == "P5"
        assert code_of("/ask", b"no json")[0] == 400
        assert code_of("/ask", b"x" * 20_000)[0] == 413
        assert code_of("/other", b"{}")[0] == 404
    finally:
        s.shutdown()


def test_server_starts_as_a_program():
    p = subprocess.Popen([sys.executable, str(APP / "server.py")], env=os.environ | {"PORT": "0"}, stdout=subprocess.PIPE, text=True)
    try:
        assert p.stdout.readline().startswith("Listening on")
    finally:
        p.kill()
        p.wait()


def test_lab_uses_the_same_file():
    lab = json.loads((ROOT / "labs" / "a-desk-that-answers.json").read_text(encoding="utf-8"))
    assert lab["setup"] == (APP / "desk.py").read_text(encoding="utf-8")
