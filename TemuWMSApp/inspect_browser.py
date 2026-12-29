from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
lines = (ROOT / "wms_reader.py").read_text(encoding="utf-8").splitlines()
for start, end in ((220, 280),):
    for i in range(start - 1, min(end, len(lines))):
        sys.stdout.buffer.write(f"{i + 1}: {lines[i]}\n".encode("utf-8", errors="backslashreplace"))
