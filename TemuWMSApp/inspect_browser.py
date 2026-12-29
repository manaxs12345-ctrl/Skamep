from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "wms_reader.py"
lines = source.read_text(encoding="utf-8").splitlines()
needles = ("launch_persistent_context", "launch(", "msedge", "chrome", "executable_path", "user_data_dir", "browser_type")
shown = set()
for i, line in enumerate(lines):
    if any(term in line.casefold() for term in needles):
        for j in range(max(0, i - 5), min(len(lines), i + 9)):
            if j not in shown:
                print(f"{j + 1}: {lines[j]}")
                shown.add(j)
        print("---")
