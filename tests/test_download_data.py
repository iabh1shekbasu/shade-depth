import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from scripts import download_data as data


class DownloadTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "data"
        self.archive = Path(tmp.name) / "test.tar.gz"

    def bundle(self, extra=()):
        names = list(data.FILES) + [f"{d}/sample.json" for d in data.FOLDERS]
        with tarfile.open(self.archive, "w:gz") as tar:
            for name in names + list(extra):
                info = tarfile.TarInfo(name)
                info.size = 2
                tar.addfile(info, io.BytesIO(b"{}"))
        return hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def test_download_once_and_reuse_offline(self):
        with patch.object(data, "SHA256", self.bundle()), patch(
                "huggingface_hub.hf_hub_download", return_value=str(self.archive)) as fetch:
            data.ensure_data(self.root)
            self.assertTrue(data.ready(self.root))
            data.ensure_data(self.root)
            fetch.assert_called_once_with(repo_id=data.REPO_ID, repo_type="dataset",
                                          filename=data.ARCHIVE, revision=data.REVISION, token=False)

    def test_bad_digest_and_traversal(self):
        digest = self.bundle(["../outside"])
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            data.unpack(self.archive, self.root)
        with patch.object(data, "SHA256", digest), self.assertRaisesRegex(ValueError, "Unsafe"):
            data.unpack(self.archive, self.root)
        self.assertFalse((self.root.parent / "outside").exists())
        self.assertFalse(data.ready(self.root))

    def test_partial_data_preserved(self):
        path = self.root / data.FILES[0]
        path.parent.mkdir(parents=True)
        path.write_text("local")
        with patch.object(data, "SHA256", self.bundle()), self.assertRaises(FileExistsError):
            data.unpack(self.archive, self.root)
        self.assertEqual(path.read_text(), "local")
        self.assertFalse((self.root / data.FILES[1]).exists())
