"""Trusted synthetic CLI/HTTP integration probe, never a House-model score.

Run only in the hardened Linux image. A separate loopback server checks the real
client's request and returns fixed toy code. This file is excluded from the image.
"""
from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


MOCK_MODEL = "synthetic-http-probe"
MOCK_TOKEN = "mock-only-not-a-real-credential"
TOY_CODE = """import json, os
from pathlib import Path
assert not any(key.startswith('MODEL_') or 'proxy' in key.lower() for key in os.environ)
values = json.loads((Path(os.environ['TASK_DIR']) / 'data.json').read_text())
(Path(os.environ['OUTPUT_DIR']) / 'results.json').write_text(json.dumps({'total': sum(values)}))
"""


def serve(state: Path) -> None:
    """Validate bounded requests and return one deterministic completion shape."""
    requests: list[dict] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args) -> None:
            pass  # Never log request headers or raw prompts.

        def do_POST(self) -> None:
            try:
                assert self.path == "/v1/chat/completions", "Wrong HTTP route"
                assert self.headers.get("Authorization") == "Bearer " + MOCK_TOKEN, "Wrong bearer"
                assert self.headers.get_content_type() == "application/json", "Wrong content type"
                length = int(self.headers.get("Content-Length", "0"))
                assert 0 < length <= 128 * 1024, "Invalid request size"
                payload = json.loads(self.rfile.read(length))
                assert set(payload) == {"model", "messages", "max_tokens", "n", "temperature", "seed", "chat_template_kwargs"}
                assert payload["model"] == MOCK_MODEL, "Injected model alias was not used"
                assert payload["max_tokens"] == 4000 and payload["n"] == 1
                assert payload["temperature"] == 0 and payload["seed"] == 42
                assert payload["chat_template_kwargs"] == {"enable_thinking": False}
                messages = payload["messages"]
                assert isinstance(messages, list) and len(messages) == 2
                assert [item["role"] for item in messages] == ["system", "user"]
                assert all(set(item) == {"role", "content"} and isinstance(item["content"], str) for item in messages)
                assert "data.json" in messages[1]["content"]
                assert "Sum numbers" in messages[1]["content"]
                requests.append({"method": "POST", "path": self.path, "model": payload["model"],
                                 "bearer_matches": True, "content_type": "application/json",
                                 "max_tokens": payload["max_tokens"], "n": payload["n"],
                                 "temperature": payload["temperature"], "seed": payload["seed"],
                                 "enable_thinking": False, "message_roles": [item["role"] for item in messages]})
                (state / "requests.json").write_text(json.dumps(requests))
                body = json.dumps({"choices": [{"finish_reason": "stop", "message": {
                    "role": "assistant", "content": json.dumps({"code": TOY_CODE, "deliverables": ["results.json"]})}}]}).encode()
                self.send_response(200)
            except (AssertionError, ValueError, KeyError, TypeError) as exc:
                (state / "server-error.txt").write_text(str(exc)[:2000])
                body = b'{"error":"synthetic request contract failed"}'
                self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.timeout = 5
    ready = state / "ready.tmp"
    ready.write_text(json.dumps({"port": server.server_port}))
    ready.replace(state / "ready.json")  # Publish only a complete readiness record.
    try:
        server.serve_forever()
    finally:
        server.server_close()


def probe() -> dict:
    """Launch the exact CLI, then check request, diagnostic and deliverable evidence."""
    output = Path("/app/output")
    assert not any(output.iterdir()), "Use a fresh probe output directory"
    with tempfile.TemporaryDirectory(prefix="http-probe-") as temporary:
        state = Path(temporary)
        server = subprocess.Popen([sys.executable, "-B", __file__, "--serve", str(state)],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 5
            while not (state / "ready.json").exists():
                assert server.poll() is None, "Mock server exited before readiness"
                assert time.monotonic() < deadline, "Mock server readiness timed out"
                time.sleep(0.02)
            port = json.loads((state / "ready.json").read_text())["port"]
            environment = os.environ.copy()
            environment.update(MODEL_ENDPOINT=f"http://127.0.0.1:{port}", MODEL_NAME=MOCK_MODEL,
                               MODEL_TOKEN=MOCK_TOKEN, HTTP_PROXY="http://127.0.0.1:1",
                               HTTPS_PROXY="http://127.0.0.1:1", NO_PROXY="127.0.0.1,localhost")
            # Override lowercase variants in this synthetic fixture too: urllib
            # gives them precedence. The participant client changes neither case.
            environment.update(http_proxy=environment["HTTP_PROXY"], https_proxy=environment["HTTPS_PROXY"],
                               no_proxy=environment["NO_PROXY"])
            command = [sys.executable, "-m", "agenthon_agent.cli", "solve", "--task-dir", "/input", "--out", "/app/output"]
            started = time.monotonic()
            result = subprocess.run(command, env=environment, stdin=subprocess.DEVNULL,
                                    capture_output=True, text=True, timeout=40, check=False)
            elapsed = time.monotonic() - started
            server_error = state / "server-error.txt"
            assert not server_error.exists(), server_error.read_text() if server_error.exists() else ""
            assert result.returncode == 0, result.stderr[-4000:]
            assert result.stdout == "", "CLI diagnostics must not use stdout"
            diagnostic = json.loads(result.stderr)
            assert diagnostic["completed"] is True and diagnostic["model_requests"] == 1
            assert diagnostic["deliverables"] == ["results.json"]
            requests = json.loads((state / "requests.json").read_text())
            assert len(requests) == 1, "Expected exactly one attempted and received request"
            assert sorted(path.name for path in output.iterdir()) == ["results.json"]
            values = json.loads((output / "results.json").read_text())
            assert values == {"total": 10}
            return {"synthetic_only": True, "house_model": "not tested", "http_cli_probe": "passed",
                    "cli_exit_code": result.returncode, "cli_model_requests": diagnostic["model_requests"],
                    "elapsed_seconds": elapsed, "requests_received": len(requests), "request": requests[0],
                    "proxy_no_proxy_check": "passed", "child_model_environment_absent": True, "result": values}
        finally:
            server.terminate()
            try:
                server.wait(timeout=3)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=3)
            if server.stderr is not None:
                server.stderr.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", type=Path)
    args = parser.parse_args()
    from agenthon_agent.execution import validate_runtime
    validate_runtime()  # Refuse the host before staging or process creation.
    if args.serve:
        serve(args.serve)
        return
    evidence = Path("/evidence/http-cli.json")
    try:
        result = probe()
    except Exception as exc:
        evidence.write_text(json.dumps({"synthetic_only": True, "http_cli_probe": "failed", "reason": str(exc)[:4000]}))
        raise
    evidence.write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
