"""Run the eight stages with non-loopback Python socket connections denied."""
import argparse
import ipaddress
import json
import os
import socket
import tempfile
from pathlib import Path
from unittest.mock import patch

def guarded_connect(original):
    def connect(sock,address):
        if sock.family in (socket.AF_INET,socket.AF_INET6) and not ipaddress.ip_address(address[0]).is_loopback:
            raise RuntimeError("Outbound network denied by offline test")
        return original(sock,address)
    return connect

def verify(job, expected, model, port):
    from engine import STAGES
    logs = job["logs"]
    results = job["results"]
    if job["status"] != "complete" or job["error"]:
        return False
    if list(results) != list(STAGES) or [log["stage"] for log in logs] != list(STAGES):
        return False
    for log in logs:
        if log["endpoint"] != f"127.0.0.1:{port}/api/chat" or log["model"] != model or not log["tokens"]:
            return False
    for stage, (_, fields) in STAGES.items():
        if set(results[stage]) != set(fields):
            return False
    score = results["Qualification"]["score"]
    quote = results["Prospect research"]["quote"]
    return (type(score) is int and 0 <= score <= 100
            and bool(quote) and quote in job["snapshot"]["evidence"]
            and results["Buying signal"]["signal"] in ("active", "emerging", "absent")
            and results["Reply classification"]["intent"] == expected)


def acceptance(output):
    from fastapi.testclient import TestClient
    reports = []
    with patch.object(socket.socket, "connect", guarded_connect(socket.socket.connect)):
        import app
        samples = json.loads((app.ROOT / "static/examples.json").read_text(encoding="utf8"))
        with tempfile.TemporaryDirectory() as temp, patch.object(app, "DATABASE", Path(temp)/"test.db"):
            with TestClient(app.app) as client:
                for sample, expected in zip(samples, ("interested", "later"), strict=True):
                    response = client.post("/api/jobs", json=sample)
                    response.raise_for_status()
                    job = client.get("/api/jobs/" + str(response.json()["id"])).json()
                    passed = verify(job, expected, app.engine.MODEL, app.engine.PORT)
                    reports.append({"expected_reply": expected, "passed": passed, "job": job})
                    print(sample["product"], "PASS" if passed else "FAIL", job["error"], flush=True)
                scores = [row["score"] for row in client.get("/api/jobs").json()]
    ok = len(reports) == 2 and all(r["passed"] for r in reports) and scores == sorted(scores, reverse=True)
    report = {"test": "Python process loopback-only acceptance", "passed": ok, "runs": reports}
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf8")
    return ok

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=Path("evidence/offline.json"))
    raise SystemExit(0 if acceptance(parser.parse_args().output) else 1)
