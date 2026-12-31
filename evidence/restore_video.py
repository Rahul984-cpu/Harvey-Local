"""Reconstruct the full frame-rate browser recording without overwriting any files."""
from pathlib import Path
import hashlib

root = Path(__file__).resolve().parent
data = b"".join((root / "original" / f"part-{i}").read_bytes() for i in range(1,10))
if hashlib.sha256(data).hexdigest() != "726226330373ac125003f97d5619463cb3e1d8ed15a10ab307e230d01bd21f91":
    raise SystemExit("Recording checksum mismatch")
with (root / "Harvey-Full.webm").open("xb") as output:
    output.write(data)
print("Verified and restored evidence/Harvey-Full.webm")
