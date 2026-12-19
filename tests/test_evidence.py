import hashlib
import json
import shutil
from zipfile import ZipFile

import pytest

from determinagent.eval import evidence


def test_independent_restore(tmp_path):
    source = tmp_path / "trial"
    files = source / "direct"
    files.mkdir(parents=True)
    (files / "raw.reply.txt").write_bytes(b"original\r\n")
    (source / "manifest.json").write_bytes(b"{}")
    bundle = tmp_path / "private.zip"
    digest = evidence.pack(source, bundle)
    assert digest == hashlib.sha256(bundle.read_bytes()).hexdigest()
    retrieved = tmp_path / "download.zip"
    shutil.copyfile(bundle, retrieved)
    target = tmp_path / "recovered"
    assert evidence.verify(retrieved, digest, target) == 2
    assert (target / "trial/direct/raw.reply.txt").read_bytes() == b"original\r\n"
    with pytest.raises(FileExistsError):
        evidence.verify(bundle, digest, target)
    with pytest.raises(FileExistsError):
        evidence.pack(source, bundle)
    with pytest.raises(ValueError, match="separate"):
        evidence.pack(source, source / "copy.zip")
    retrieved.write_bytes(retrieved.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="Archive SHA"):
        evidence.verify(retrieved, digest, tmp_path / "failed")
    assert not (tmp_path / "failed").exists()


def test_single_file_and_unsafe_sources(tmp_path):
    one = tmp_path / "sealed.yaml"
    one.write_bytes(b"sample")
    bundle = tmp_path / "single.zip"
    assert evidence.verify(bundle, evidence.pack(one, bundle)) == 1
    folder = tmp_path / "run"
    folder.mkdir()
    dest = tmp_path / "copy.zip"
    with pytest.raises(ValueError, match="No evidence"):
        evidence.pack(folder, dest)
    (folder / "linked").symlink_to(one)
    with pytest.raises(ValueError, match="non-regular"):
        evidence.pack(folder, dest)
    assert not dest.exists()


@pytest.mark.parametrize("name", ["../input", "/input", "D:/x", "a\\b", "a/.env", "kaggle.json", "NUL", "name."])
def test_unsafe_name(name):
    with pytest.raises(ValueError):
        evidence.check_name(name)


@pytest.mark.parametrize("extra", [True, False])
def test_incomplete_archive(tmp_path, extra):
    path = tmp_path / "invalid.zip"
    with ZipFile(path, "w") as z:
        z.writestr(evidence.MANIFEST, json.dumps({"trial": "wrong"}))
        z.writestr("trial", "data")
        if extra:
            z.writestr("unlisted", "more")
    with pytest.raises(ValueError, match="inventory" if extra else "Member"):
        evidence.verify(path, hashlib.sha256(path.read_bytes()).hexdigest(), tmp_path / "out")
    assert not (tmp_path / "out").exists()
