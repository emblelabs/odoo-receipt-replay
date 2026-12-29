"""A local inference trial on twelve fictional emails. The evaluator is separate."""
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
import argparse
import hashlib
import json
import socket
import subprocess
import time

ROOT = Path(__file__).resolve().parent
DIGEST = "9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031"
POLICY = """Decide whether a buyer can review a proposed delivery split for purchase order P00001, item BX-24, total 12 units. Read only the email provided.
Use draft only for an explicit current confirmation of delivery of this exact order and item. Both 8 January 2027 and 15 January 2027 must have clear positive quantities in units, totaling 12. Match each quantity to its date regardless of order. Written numbers count. Use a clear correction over superseded text.
Hold for any other case, including a different order or item, uncertainty, withdrawals, incompatible units, other dates and shipping dates without confirmed delivery dates.
Output action draft with the two exact counts as jan08 and jan15, or action hold with both counts zero. A draft still needs human approval."""
SCHEMA = {"type": "object", "properties": {
    "action": {"type": "string", "enum": ["draft", "hold"]},
    "jan08": {"type": "integer"}, "jan15": {"type": "integer"}},
    "required": ["action", "jan08", "jan15"], "additionalProperties": False}


def request(mail):
    return dict(model="split-test", temperature=0, seed=42, max_tokens=96,
                messages=[dict(role="system", content=POLICY), dict(role="user", content=mail)],
                json_schema=SCHEMA, cache_prompt=False)


def local(port, endpoint, payload=None):
    with closing(HTTPConnection("127.0.0.1", port, timeout=90)) as conn:
        conn.request("POST" if payload else "GET", endpoint,
                     json.dumps(payload) if payload else None, {"Content-Type": "application/json"})
        resp = conn.getresponse()
        if resp.status != 200:
            raise RuntimeError(f"Local server returned {resp.status}")
        return json.loads(resp.read())


def run(model, out):
    if hashlib.sha256(model.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Expected the listed Qwen3-0.6B-Q8_0.gguf file")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    mail = json.loads((ROOT / "mail.json").read_text(encoding="utf-8"))
    with out.open("x", encoding="utf-8") as handle:
        server = subprocess.Popen(["llama-server", "-m", str(model), "--host", "127.0.0.1",
            "--port", str(port), "--alias", "split-test", "-c", "2048", "-np", "1",
            "--reasoning", "off", "--no-cache-prompt", "--no-webui"])
        try:
            for _ in range(120):
                if server.poll() is not None:
                    raise RuntimeError("Server stopped before inference")
                try:
                    if local(port, "/health").get("status") == "ok":
                        break
                except (OSError, RuntimeError):
                    pass
                time.sleep(.25)
            else:
                raise RuntimeError("Server startup timed out")
            for key, message in mail.items():
                payload = request(message)
                resp = local(port, "/v1/chat/completions", payload)
                reply = resp["choices"][0]
                record = dict(case=key, request_sha256=hashlib.sha256(json.dumps(payload).encode()).hexdigest(),
                              raw=reply["message"]["content"], finish=reply["finish_reason"])
                handle.write(json.dumps(record) + "\n")
                handle.flush()
                print(key, record["raw"], flush=True)
        finally:
            server.terminate()
            server.wait(timeout=30)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("new_output", type=Path)
    args = parser.parse_args()
    run(args.model, args.new_output)
