"""Extract the supplied dataset without changing its original archive."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import shutil
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "supplychain_iq_data_and_scripts.zip"
DEST = ROOT / "baseline"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    if DEST.exists():
        raise SystemExit("Baseline already exists; refusing to overwrite it.")
    with zipfile.ZipFile(ARCHIVE) as archive:
        entries = archive.infolist()
        seen = set()
        for entry in entries:
            name = entry.filename.replace("\\", "/")
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or ":" in name or stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError(f"Unsafe archive entry: {name}")
            if name.casefold() in seen:
                raise ValueError(f"Duplicate archive entry: {name}")
            seen.add(name.casefold())
        if sum(e.file_size for e in entries) > 256 * 1024 * 1024:
            raise ValueError("Archive exceeds the expected extraction size.")
        DEST.mkdir()
        for entry in entries:
            target = DEST.joinpath(*PurePosixPath(entry.filename.replace("\\", "/")).parts)
            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(entry) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output)
    report = ROOT / "reports"
    report.mkdir(exist_ok=True)
    hashes = {"archive": {"file": ARCHIVE.name, "sha256": sha256(ARCHIVE)},
              "files": [{"file": p.relative_to(DEST).as_posix(), "bytes": p.stat().st_size,
                         "sha256": sha256(p)} for p in sorted(DEST.rglob("*")) if p.is_file()]}
    (report / "baseline_hashes.json").write_text(json.dumps(hashes, indent=2), encoding="utf-8")
    print(f"Extracted {len(hashes['files'])} files; baseline hashes saved.")


if __name__ == "__main__":
    main()
