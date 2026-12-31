"""Record Windows adapter status during the real two-product acceptance test."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

import psutil

def snapshot():
    addresses = psutil.net_if_addrs()
    active = []
    wifi = []
    for name, stat in psutil.net_if_stats().items():
        key = name.lower()
        if "wi-fi" in key or "wireless" in key or "wlan" in key:
            wifi.append(stat.isup)
        if not stat.isup or key.startswith(("loopback", "vethernet (wsl")):
            continue
        if any(a.family.name in ("AF_INET", "AF_INET6") for a in addresses.get(name, [])):
            active.append(name)
    return {"utc":datetime.now(timezone.utc).isoformat(), "wifi_detected":bool(wifi),
            "wifi_up":any(wifi), "other_or_active_links":len(active)}

def disconnected(row):
    return row["wifi_detected"] and not row["wifi_up"] and row["other_or_active_links"] == 0

def main():
    os.chdir(Path(__file__).resolve().parent)
    print("Turn off Wi-Fi and unplug Ethernet. Keep this window open.", flush=True)
    if "--check" in sys.argv:
        print(snapshot())
        return 0
    while not disconnected(snapshot()):
        time.sleep(1)
    print("Disconnected. Running two campaigns. Wait for the final result.", flush=True)
    report = Path("evidence/physical-offline.json")
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        output = Path(folder)/"result.json"
        samples = [snapshot()]
        process = subprocess.Popen([sys.executable,"acceptance.py","--output",str(output)])
        while process.poll() is None:
            time.sleep(1)
            samples.append(snapshot())
        samples.append(snapshot())
        data = json.loads(output.read_text(encoding="utf8")) if output.exists() else {}
    passed = process.returncode == 0 and data.get("passed") and all(map(disconnected,samples))
    result = {"passed":bool(passed),"monitor":"Windows adapter samples, excluding loopback and WSL virtual switch",
              "samples":samples,"acceptance":data}
    report.write_text(json.dumps(result,indent=2),encoding="utf8")
    print("PASS" if passed else "FAIL", report, "You can reconnect now.",flush=True)
    return 0 if passed else 1

if __name__ == "__main__":
    sys.exit(main())
