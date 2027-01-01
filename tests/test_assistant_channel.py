"""Connection of Claude Desktop with the open model: the local channel, its button, and the extension.

Reference of the numbers: statics of simply supported beams (tests/test_assistant_reading.py).
"""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from rafistruct import APP_NAME
from rafistruct.assistant import channel, reading
from test_assistant_reading import L, W, _beams

ROOT = Path(__file__).resolve().parent.parent
MOMENT = {"tool": "read_table", "arguments": {"table": "Frame forces", "cases": ["G"], "largest": "M3", "limit": 1}}


def _ask(doc, request, busy=False):
    line = request if isinstance(request, bytes) else json.dumps(request).encode()
    out = channel.answer(doc, line, busy)
    assert out.endswith(b"\n") and out.count(b"\n") == 1
    return json.loads(out)


def _m3(result):
    return dict(zip(result["columns"], result["rows"][0]))["M3"]


# --- requests and answers, no Qt --------------------------------------------------------------
def test_answers():
    doc = _beams()
    assert _m3(_ask(doc, MOMENT)["result"]) == pytest.approx(2 * W * L ** 2 / 8, rel=1e-6)
    assert "no frame 'Q'" in _ask(doc, {"tool": "member_check", "arguments": {"frame": "Q"}})["error"]
    for bad in (b"hello\n", b"[1]\n", b"{}\n", b'{"tool": "selection", "arguments": [1]}\n', b"\xff\xfe\n"):
        assert set(_ask(doc, bad)) == {"error"}


def test_error_of_the_program_is_not_an_empty_answer(monkeypatch, capsys):
    monkeypatch.setattr(channel, "call", lambda *a: 1 / 0)
    assert "ZeroDivisionError" in _ask(_beams(), {"tool": "selection"})["error"]
    assert "ZeroDivisionError" in capsys.readouterr().err


def test_selection_stays_while_a_dialog_is_open():
    doc = _beams()
    request = {"tool": "select_elements", "arguments": {"frames": ["B1"]}}
    assert "dialog is open" in _ask(doc, request, busy=True)["error"] and not doc.selection
    assert _ask(doc, {"tool": "selection"}, busy=True)["result"]["total"] == 0
    assert _ask(doc, request)["result"]["total"] == 1


def test_channel_name_differs_between_users():
    a, b = channel.channel_name("C:\\Users\\Thiên"), channel.channel_name("C:\\Users\\b")
    assert a != b and a == channel.channel_name("C:\\Users\\Thiên") and a.isascii()


# --- the channel --------------------------------------------------------------------------------
@pytest.fixture
def app(monkeypatch, tmp_path):
    pytest.importorskip("PySide6", exc_type=ModuleNotFoundError)
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    # another channel than a program that runs on this computer
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _wait(app, ready, seconds=20.0):
    end = time.monotonic() + seconds
    while not ready():
        assert time.monotonic() < end, "no answer"
        app.processEvents()
        time.sleep(0.002)


def _connect(name):
    from PySide6.QtNetwork import QLocalSocket
    s = QLocalSocket()
    s.connectToServer(name)
    return s if s.waitForConnected(1000) else None


def test_server_on_and_off(app):
    from rafistruct.gui.assistant_ui import AssistantServer
    docs = [_beams()]
    server = AssistantServer(lambda: docs[0])
    assert not server.is_on() and _connect(server.name) is None      # off until it is switched on
    server.start()
    try:
        s = _connect(server.name)
        line = json.dumps(MOMENT).encode() + b"\n"
        s.write(line[:20])                      # a request can arrive in pieces, and two at once
        s.flush()
        for _ in range(20):
            app.processEvents()
        assert not s.canReadLine()
        s.write(line[20:] + b'{"tool": "selection"}\n')
        answers = []

        def ready():
            while s.canReadLine():
                answers.append(json.loads(bytes(s.readLine())))
            return len(answers) == 2
        _wait(app, ready)
        assert _m3(answers[0]["result"]) == pytest.approx(2 * W * L ** 2 / 8, rel=1e-6)
        assert answers[1] == {"result": {"selected": {}, "total": 0}}
        docs[0] = _beams(run=False)             # the model that is open now, not the one at the start
        s.write(line)
        answers.clear()
        _wait(app, lambda: s.canReadLine())
        assert "analysis has not been run" in json.loads(bytes(s.readLine()))["error"]
        with pytest.raises(RuntimeError, match="Another window"):
            AssistantServer(lambda: docs[0]).start()
        assert server.is_on()
    finally:
        server.stop()
    _wait(app, lambda: s.state() == s.LocalSocketState.UnconnectedState)
    assert not server.is_on() and _connect(server.name) is None
    server.start()                              # and on again
    server.stop()


def test_too_long_request_is_cut_off(app, monkeypatch):
    from rafistruct.gui import assistant_ui
    monkeypatch.setattr(assistant_ui, "MAX_REQUEST", 1000)
    server = assistant_ui.AssistantServer(_beams)
    server.start()
    try:
        s = _connect(server.name)
        s.write(b"x" * 5000)
        _wait(app, lambda: s.state() == s.LocalSocketState.UnconnectedState)
    finally:
        server.stop()


# --- the extension ------------------------------------------------------------------------------
def test_description_has_every_tool():
    d = channel.description()
    assert [t["name"] for t in d["tools"]] == list(reading.TOOLS)
    assert d["app"] == APP_NAME and json.loads(json.dumps(d)) == d


OLD = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
    {"jsonrpc": "2.0", "method": "notifications/initialized"}]
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {},
        "io.modelcontextprotocol/clientInfo": {"name": "test", "version": "1"}}


@pytest.mark.parametrize("era", ["2025-11-25", "2026-07-28"])
def test_extension_with_the_real_channel(app, tmp_path, era):
    """The extension as Claude Desktop starts it, in the older and the present version of the protocol: tools, a number,
    an error, and the program switched off."""
    node, source = shutil.which("node"), ROOT / "packaging" / "claude_desktop"
    if node is None or not (source / "node_modules").is_dir():
        pytest.skip("needs Node.js and 'npm ci' in packaging/claude_desktop")
    from rafistruct.gui.assistant_ui import AssistantServer
    folder = tmp_path / "extension"
    folder.mkdir()
    shutil.copy(source / "server.mjs", folder)
    shutil.copytree(source / "node_modules", folder / "node_modules")
    (folder / "description.json").write_text(json.dumps(channel.description()), encoding="utf-8")
    out = (tmp_path / "out.txt").open("w+b")
    p = subprocess.Popen([node, str(folder / "server.mjs")], stdin=subprocess.PIPE, stdout=out, env=dict(os.environ))
    server = AssistantServer(_beams)

    def ask(k, method, params):
        if era == "2026-07-28":
            params = {**params, "_meta": META}
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": k, "method": method, "params": params}).encode() + b"\n")
        p.stdin.flush()
        found = []

        def ready():
            assert p.poll() is None, "the extension stopped"
            lines = (tmp_path / "out.txt").read_bytes().split(b"\n")[:-1]
            found[:] = [m for m in map(json.loads, lines) if m.get("id") == k]
            return bool(found)
        _wait(app, ready)
        assert "result" in found[0], found[0]
        return found[0]["result"]

    def tool(k, name, arguments):
        r = ask(k, "tools/call", {"name": name, "arguments": arguments})
        return r.get("isError", False), r["content"][0]["text"]

    try:
        if era != "2026-07-28":
            for m in OLD:
                p.stdin.write(json.dumps(m).encode() + b"\n")
            p.stdin.flush()
        tools = ask(2, "tools/list", {})["tools"]
        assert [t["name"] for t in tools] == list(reading.TOOLS)
        assert [t["name"] for t in tools if not t["annotations"]["readOnlyHint"]] == ["propose_changes"]
        assert tools[1]["inputSchema"]["properties"] == reading.TOOLS[tools[1]["name"]].properties
        failed, text = tool(3, "model_overview", {})
        assert failed and "is not running, or its connection is off" in text
        server.start()
        failed, text = tool(4, MOMENT["tool"], MOMENT["arguments"])
        assert not failed and _m3(json.loads(text)) == pytest.approx(2 * W * L ** 2 / 8, rel=1e-6)
        failed, text = tool(5, "member_check", {"frame": "Q"})
        assert failed and "no frame 'Q'" in text
    finally:
        server.stop()
        p.stdin.close()
        try:
            assert p.wait(10) == 0             # Claude Desktop closes it in this way
        finally:
            p.kill()
            out.close()
