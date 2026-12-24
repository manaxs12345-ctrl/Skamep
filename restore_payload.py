from __future__ import annotations

import base64
import hashlib
import io
import lzma
from pathlib import Path, PurePosixPath
import tarfile

ROOT = Path(__file__).resolve().parent
PAYLOAD = ROOT / "build_payload"
EXPECTED_SHA256 = "ca347158ac8470c84ef98860cae4da9e2a81a4458f9454246693ddc1c8b80004"
SOURCE_ROOT = "Conso_Dashboard_2.1.1_Windows_Project"

def main() -> None:
    parts = sorted(PAYLOAD.glob("source_*.b64"))
    expected_names = [f"source_{i:02d}.b64" for i in range(10)]
    actual_names = [p.name for p in parts]
    if actual_names != expected_names:
        raise SystemExit(f"Build payload incomplete: found {actual_names}")

    encoded = "".join(p.read_text(encoding="ascii").strip() for p in parts)
    try:
        compressed = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        raise SystemExit(f"Invalid base64 build payload: {exc}") from exc

    digest = hashlib.sha256(compressed).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(
            "Build payload checksum mismatch: "
            f"expected {EXPECTED_SHA256}, got {digest}"
        )

    try:
        tar_bytes = lzma.decompress(compressed)
    except lzma.LZMAError as exc:
        raise SystemExit(f"Cannot decompress verified source payload: {exc}") from exc

    restored = 0
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:") as archive:
        for member in archive.getmembers():
            path_parts = PurePosixPath(member.name).parts
            if not path_parts or path_parts[0] != SOURCE_ROOT:
                raise SystemExit(f"Unexpected path in source archive: {member.name}")
            if len(path_parts) == 1:
                continue
            if not member.isfile() and not member.isdir():
                raise SystemExit(f"Unsupported archive entry: {member.name}")

            target = ROOT.joinpath(*path_parts[1:])
            if ROOT not in target.resolve().parents and target.resolve() != ROOT:
                raise SystemExit(f"Unsafe archive path: {member.name}")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue

            source = archive.extractfile(member)
            if source is None:
                raise SystemExit(f"Cannot read archive file: {member.name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read())
            restored += 1

    required = [
        "app.py", "wms_reader.py", "normalize.py", "persistence.py",
        "window_layout.py", "version_info.txt", "requirements-windows.txt",
        "conso_dashboard.ico",
    ]
    missing = [name for name in required if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit(f"Restored archive is incomplete; missing: {missing}")

    print(f"Restored {restored} source files from verified payload SHA256 {digest}")

if __name__ == "__main__":
    main()
