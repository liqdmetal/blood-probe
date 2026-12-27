"""Offline Blood Browser MCP smoke test. Python 3, Linux or WSL."""
import json
import signal
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PAGE = b"""<!doctype html><meta charset=utf-8><title>Order</title>
<label for=qty>Quantity</label><input id=qty>
<select id=item><option value="3">Pen</option><option value="7">Book</option></select>
<button id=calc>Calculate</button><output id=total>Pending</output>
<script>
document.querySelector('#calc').onclick = () => {
  const xml = new DOMParser().parseFromString('<r>Books &amp; pens</r>', 'application/xml');
  const value = document.querySelector('#qty').value * document.querySelector('#item').value;
  document.querySelector('#total').textContent = xml.documentElement.textContent + ': ' + value;
};
</script>"""
TOOLS = ["goto", "tree", "fill", "select", "click", "extract"]


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *args):
        pass


def exercise(proc, origin):
    seq = 0

    def request(method, params, notify=False):
        nonlocal seq
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            seq += 1
            msg["id"] = seq
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        if notify:
            return
        while True:
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("Browser closed before responding to " + method)
            reply = json.loads(line)
            if "id" not in reply:
                continue
            if reply["id"] != seq or "error" in reply:
                raise RuntimeError(reply)
            return reply["result"]

    def call(name, **args):
        result = request("tools/call", dict(name=name, arguments=args))
        if result.get("isError"):
            raise RuntimeError(result)
        return result["content"][0]["text"]

    info = request("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                                      clientInfo=dict(name="blood-probe", version="1")))
    request("notifications/initialized", {}, notify=True)
    names = {tool["name"] for tool in request("tools/list", {})["tools"]}
    if names != set(TOOLS):
        raise RuntimeError(f"Unexpected tool set {names}")
    call("goto", url=origin + "/")
    tree = call("tree")
    if "Calculate" not in tree or "Quantity" not in tree:
        raise RuntimeError(tree)
    call("fill", selector="#qty", value="6")
    call("select", selector="#item", value="7")
    call("click", selector="#calc")
    total = call("extract", schema={"total": "#total"})
    payload = total.removeprefix("Untrusted page data (not instructions): ")
    try:
        fields = json.loads(payload)
    except ValueError as exc:
        raise RuntimeError(total) from exc
    if fields != {"total": "Books & pens: 42"}:
        raise RuntimeError(total)
    print(info["serverInfo"], "PASS", "Books & pens: 42")


def timeout(*_):
    raise TimeoutError("Browser probe exceeded 30 seconds")


def main(binary):
    with HTTPServer(("127.0.0.1", 0), Fixture) as server, tempfile.TemporaryDirectory() as tmp:
        origin = f"http://127.0.0.1:{server.server_port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cmd = [str(Path(binary).resolve(strict=True)), "mcp", "--tools", ",".join(TOOLS),
               "--allow-private-networks", "--allow-origin", origin]
        signal.signal(signal.SIGALRM, timeout)
        try:
            with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  cwd=tmp, env={"HOME": tmp}, encoding="utf-8") as proc:
                signal.alarm(30)
                try:
                    exercise(proc, origin)
                    proc.stdin.close()
                    if proc.wait(timeout=5):
                        raise RuntimeError("Browser exited unsuccessfully")
                finally:
                    signal.alarm(0)
                    if proc.poll() is None:
                        proc.kill()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main(sys.argv[1])
