"""Pack private evidence and verify an independently retrieved copy before handoff."""

import argparse
import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath
from shutil import copyfileobj
from zipfile import ZIP_DEFLATED, ZipFile

MANIFEST = "evidence-manifest.json"


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def check_name(name):
    parts = PurePosixPath(name).parts
    if (
        not parts
        or PurePosixPath(name).is_absolute()
        or "/".join(parts) != name
        or ":" in name
        or "\\" in name
        or any(
            p.startswith(".") or p != p.rstrip(". ") or re.match(r"(?i)^(con|nul|prn|aux|com[1-9]|lpt[1-9])(\.|$)", p)
            for p in parts
        )
        or any(p.lower() in {"kaggle.json", "credentials.json", "access_token", "id_rsa"} for p in parts)
        or name == MANIFEST
    ):
        raise ValueError("Unsafe or reserved evidence path")


def members(path):
    # iterdir propagates permission errors. Never silently omit unreadable evidence.
    if path.is_symlink() or not (path.is_dir() or path.is_file()):
        raise ValueError("Missing or non-regular evidence")
    check_name(path.name)
    if path.is_dir():
        for item in sorted(path.iterdir()):
            yield from members(item)
    else:
        yield path


def pack(source: Path, output: Path):
    """Package only a reviewed file or directory. Keep its original name and exact bytes."""
    if source.is_symlink() or output.resolve().is_relative_to(source.resolve()):
        raise ValueError("Choose an ordinary source and separate destination")
    files = {}
    for path in members(source):
        name = path.relative_to(source.parent).as_posix()
        with path.open("rb") as stream:
            files[name] = digest(stream)
    if not files:
        raise ValueError("No evidence files")
    with open(output, "xb", opener=private_file) as stream, ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        for name in files:
            archive.write(source.parent / name, name)
        archive.writestr(MANIFEST, json.dumps(files, sort_keys=True))
    with output.open("rb") as stream:
        checksum = digest(stream)
    verify(output, checksum)
    return checksum


def private_file(path, flags):
    return os.open(path, flags, 0o600)


def verify(bundle: Path, checksum: str, destination: Path | None = None):
    """Check the external digest and every member before creating a new restore directory."""
    with bundle.open("rb") as stream:
        if digest(stream) != checksum:
            raise ValueError("Archive SHA-256 mismatch")
        with ZipFile(stream) as archive:
            files = json.loads(archive.read(MANIFEST))
            names = archive.namelist()
            if (
                not files
                or not isinstance(files, dict)
                or len(names) != len(files) + 1
                or set(names) != set(files) | {MANIFEST}
            ):
                raise ValueError("Archive inventory mismatch")
            for name, expected in files.items():
                check_name(name)
                with archive.open(name) as member:
                    if digest(member) != expected:
                        raise ValueError("Member SHA-256 mismatch")
            if destination is not None:
                destination.mkdir(mode=0o700)
                for name, expected in files.items():
                    path = destination / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(name) as member, open(path, "xb", opener=private_file) as out:
                        copyfileobj(member, out)
                    with path.open("rb") as restored:
                        if digest(restored) != expected:
                            raise ValueError("Restored bytes differ")
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    save = commands.add_parser("pack")
    save.add_argument("source", type=Path)
    save.add_argument("output", type=Path)
    read = commands.add_parser("verify")
    read.add_argument("archive", type=Path)
    read.add_argument("sha256")
    read.add_argument("--restore", type=Path, help="New directory for a recovery drill")
    args = parser.parse_args()
    if args.command == "pack":
        print("Local archive SHA-256", pack(args.source, args.output))
    else:
        print("Verified files", verify(args.archive, args.sha256, args.restore))


if __name__ == "__main__":
    main()
