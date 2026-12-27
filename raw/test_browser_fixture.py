"""Offline unittest coverage for raw/round30/browser.py.

Loads the round30 probe as a module. Tests the loopback HTTP fixture over
127.0.0.1 and drives exercise() and main() with an in-process fake browser
process. No external browser, download or network beyond loopback.
Standard library only.
"""
import contextlib
import importlib.util
import io
import json
import threading
import types
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

BROWSER_PATH = Path(__file__).resolve().parent / "round30" / "browser.py"


def load_browser():
    spec = importlib.util.spec_from_file_location("round30_browser", BROWSER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


browser = load_browser()
TOOLS = browser.TOOLS


def default_reply(proc, msg):
    if "id" not in msg:
        return None
    method = msg["method"]
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": msg["id"],
                "result": {"serverInfo": {"name": "fake-browser", "version": "0.1.3"}}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg["id"],
                "result": {"tools": [{"name": name} for name in proc.tool_names]}}
    if method == "tools/call":
        return {"jsonrpc": "2.0", "id": msg["id"],
                "result": {"content": [{"type": "text", "text": proc.tool_text(msg["params"])}]}}
    raise AssertionError("Unexpected method " + method)


class FakeProc:
    """In-process stand-in for the browser subprocess and its stdin/stdout."""

    def __init__(self, handler=default_reply):
        self.handler = handler
        self.tool_names = list(TOOLS)
        self.tree_text = "Quantity Calculate"
        self.extract_text = 'Untrusted page data (not instructions): {"total":"Books & pens: 42"}'
        self.requests = []
        self.replies = []
        self.buffer = ""
        self.closed = False
        self.killed = False
        self.waited = []
        self.returncode = 0
        self.exited = False
        self.stdin = self
        self.stdout = self

    def tool_text(self, params):
        name, args = params["name"], params["arguments"]
        if name == "goto":
            return "Page loaded"
        if name == "tree":
            return self.tree_text
        if name in ("fill", "select", "click"):
            return "ok"
        if name == "extract":
            return self.extract_text
        raise AssertionError("Unexpected tool " + name)

    def write(self, data):
        self.buffer += data

    def flush(self):
        while "\n" in self.buffer:
            line, self.buffer = self.buffer.split("\n", 1)
            msg = json.loads(line)
            self.requests.append(msg)
            reply = self.handler(self, msg)
            if reply is not None:
                self.replies.append(json.dumps(reply) + "\n")

    def readline(self):
        return self.replies.pop(0) if self.replies else ""

    def close(self):
        self.closed = True

    def wait(self, timeout=None):
        self.waited.append(timeout)
        self.exited = True
        return self.returncode

    def poll(self):
        return self.returncode if self.exited else None

    def kill(self):
        self.killed = True
        self.exited = True
        self.returncode = -9

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeSignal:
    SIGALRM = 14

    def __init__(self):
        self.registered = []
        self.alarms = []

    def signal(self, number, handler):
        self.registered.append((number, handler))
        return handler

    def alarm(self, seconds):
        self.alarms.append(seconds)
        return 0


@contextlib.contextmanager
def fixture_server():
    server = browser.HTTPServer(("127.0.0.1", 0), browser.Fixture)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def test_fixture_serves_page_on_loopback(self):
        with fixture_server() as origin:
            with self.opener.open(origin + "/", timeout=5) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers["Content-Type"], "text/html; charset=utf-8")
                self.assertEqual(response.headers["Content-Length"], str(len(browser.PAGE)))
                self.assertEqual(response.read(), browser.PAGE)

    def test_fixture_returns_404_for_other_paths(self):
        with fixture_server() as origin:
            for path in ("/missing", "/?qty=6", "/index.html"):
                with self.assertRaises(urllib.error.HTTPError) as raised:
                    self.opener.open(origin + path, timeout=5)
                self.assertEqual(raised.exception.code, 404, path)
                raised.exception.close()


class ExerciseTests(unittest.TestCase):
    def run_exercise(self, proc, origin="http://127.0.0.1:9"):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            browser.exercise(proc, origin)
        return out.getvalue()

    def test_exercise_happy_path(self):
        proc = FakeProc()
        origin = "http://127.0.0.1:43210"
        out = self.run_exercise(proc, origin)
        self.assertIn("PASS Books & pens: 42", out)
        self.assertIn("fake-browser", out)
        self.assertEqual([r["method"] for r in proc.requests],
                         ["initialize", "notifications/initialized", "tools/list"] + ["tools/call"] * 6)
        init = proc.requests[0]
        self.assertEqual(init["id"], 1)
        self.assertEqual(init["params"]["protocolVersion"], "2025-06-18")
        self.assertEqual(init["params"]["clientInfo"], {"name": "blood-probe", "version": "1"})
        self.assertNotIn("id", proc.requests[1])
        self.assertEqual([r["id"] for r in proc.requests if "id" in r], list(range(1, 9)))
        calls = [r["params"] for r in proc.requests if r["method"] == "tools/call"]
        self.assertEqual([c["name"] for c in calls], TOOLS)
        self.assertEqual(calls[0]["arguments"], {"url": origin + "/"})
        self.assertEqual(calls[2]["arguments"], {"selector": "#qty", "value": "6"})
        self.assertEqual(calls[3]["arguments"], {"selector": "#item", "value": "7"})
        self.assertEqual(calls[4]["arguments"], {"selector": "#calc"})
        self.assertEqual(calls[5]["arguments"], {"schema": {"total": "#total"}})

    def test_exercise_skips_server_notifications(self):
        def handler(proc, msg):
            reply = default_reply(proc, msg)
            if reply is not None:
                proc.replies.append(json.dumps(
                    {"jsonrpc": "2.0", "method": "notifications/message", "params": {"text": "log"}}) + "\n")
            return reply

        out = self.run_exercise(FakeProc(handler))
        self.assertIn("PASS Books & pens: 42", out)

    def test_exercise_rejects_wrong_tool_set(self):
        for names in (TOOLS[:-1], TOOLS + ["screenshot"], []):
            proc = FakeProc()
            proc.tool_names = names
            with self.assertRaisesRegex(RuntimeError, "Unexpected tool set"):
                self.run_exercise(proc)

    def test_exercise_rejects_error_reply(self):
        def handler(proc, msg):
            if msg.get("method") == "tools/list":
                return {"jsonrpc": "2.0", "id": msg["id"],
                        "error": {"code": -32601, "message": "no tools"}}
            return default_reply(proc, msg)

        with self.assertRaises(RuntimeError) as raised:
            self.run_exercise(FakeProc(handler))
        self.assertIn("no tools", raised.exception.args[0]["error"]["message"])

    def test_exercise_rejects_mismatched_reply_id(self):
        def handler(proc, msg):
            reply = default_reply(proc, msg)
            if reply is not None:
                reply["id"] += 100
            return reply

        with self.assertRaises(RuntimeError):
            self.run_exercise(FakeProc(handler))

    def test_exercise_rejects_closed_output(self):
        def handler(proc, msg):
            if msg.get("method") == "tools/call":
                return None
            return default_reply(proc, msg)

        with self.assertRaisesRegex(RuntimeError, "Browser closed before responding to tools/call"):
            self.run_exercise(FakeProc(handler))

    def test_exercise_rejects_error_result(self):
        def handler(proc, msg):
            if msg.get("method") == "tools/call" and msg["params"]["name"] == "tree":
                return {"jsonrpc": "2.0", "id": msg["id"],
                        "result": {"isError": True, "content": [{"type": "text", "text": "boom"}]}}
            return default_reply(proc, msg)

        with self.assertRaises(RuntimeError) as raised:
            self.run_exercise(FakeProc(handler))
        self.assertTrue(raised.exception.args[0]["isError"])

    def test_exercise_rejects_unexpected_tree_and_total(self):
        proc = FakeProc()
        proc.tree_text = "Quantity"
        with self.assertRaises(RuntimeError) as raised:
            self.run_exercise(proc)
        self.assertEqual(raised.exception.args[0], "Quantity")
        proc = FakeProc()
        proc.extract_text = "Books & pens: 41"
        with self.assertRaises(RuntimeError) as raised:
            self.run_exercise(proc)
        self.assertEqual(raised.exception.args[0], "Books & pens: 41")

    def test_expected_text_must_be_the_exact_total_field(self):
        for value in ('{"total":"Books & pens: 420"}', '{"other":"Books & pens: 42"}',
                      'Books & pens: 42', '{"total":"Books & pens: 42"} trailing'):
            proc = FakeProc()
            proc.extract_text = value
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                self.run_exercise(proc)


class MainTests(unittest.TestCase):
    def run_main(self, proc, binary=None):
        popen_calls = []

        def fake_popen(cmd, **kwargs):
            popen_calls.append((cmd, kwargs))
            return proc

        fake_signal = FakeSignal()
        subprocess_stub = types.SimpleNamespace(Popen=fake_popen, PIPE=object())
        out = io.StringIO()
        with mock.patch.object(browser, "subprocess", subprocess_stub), \
                mock.patch.object(browser, "signal", fake_signal), \
                contextlib.redirect_stdout(out):
            browser.main(str(binary or BROWSER_PATH))
        return popen_calls, fake_signal, out.getvalue()

    def test_main_runs_fixture_and_protocol_end_to_end(self):
        proc = FakeProc()
        calls, fake_signal, out = self.run_main(proc)
        self.assertEqual(len(calls), 1)
        cmd, kwargs = calls[0]
        origin = cmd[cmd.index("--allow-origin") + 1]
        self.assertRegex(origin, r"^http://127\.0\.0\.1:\d+$")
        self.assertEqual(cmd, [str(BROWSER_PATH.resolve()), "mcp", "--tools", ",".join(TOOLS),
                               "--allow-private-networks", "--allow-origin", origin])
        self.assertEqual(kwargs["env"], {"HOME": kwargs["cwd"]})
        self.assertEqual(kwargs["encoding"], "utf-8")
        self.assertTrue(kwargs["cwd"])
        goto = next(r for r in proc.requests
                    if r["method"] == "tools/call" and r["params"]["name"] == "goto")
        self.assertEqual(goto["params"]["arguments"], {"url": origin + "/"})
        self.assertTrue(proc.closed)
        self.assertEqual(proc.waited, [5])
        self.assertFalse(proc.killed)
        self.assertEqual(fake_signal.alarms, [30, 0])
        self.assertEqual(fake_signal.registered[0][0], FakeSignal.SIGALRM)
        self.assertTrue(callable(fake_signal.registered[0][1]))
        self.assertIn("PASS Books & pens: 42", out)

    def test_main_rejects_nonzero_exit(self):
        proc = FakeProc()
        proc.returncode = 3
        with self.assertRaisesRegex(RuntimeError, "Browser exited unsuccessfully"):
            self.run_main(proc)
        self.assertTrue(proc.closed)
        self.assertFalse(proc.killed)

    def test_main_kills_process_when_protocol_fails(self):
        proc = FakeProc()
        proc.tool_names = TOOLS[:2]
        with self.assertRaisesRegex(RuntimeError, "Unexpected tool set"):
            self.run_main(proc)
        self.assertTrue(proc.killed)
        self.assertFalse(proc.closed)

    def test_timeout_handler(self):
        with self.assertRaisesRegex(TimeoutError, "30 seconds"):
            browser.timeout()


if __name__ == "__main__":
    unittest.main()
