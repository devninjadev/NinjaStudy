import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import package


class TestPackageSnapshot(unittest.TestCase):
    def test_receipt_and_package_use_the_same_commit(self):
        commit = "1" * 40
        fixture = package.git("rev-parse", "HEAD").decode().strip()
        entries = package.git("ls-tree", "-r", "-z", fixture, "--", package.NAME)
        imports = package.git("show", f"{fixture}:source-import.json")
        git = package.git

        def from_snapshot(*args):
            if args == ("rev-parse", "HEAD"):
                return commit.encode()
            if args == ("ls-tree", "-r", "-z", commit, "--", package.NAME):
                return entries
            if args == ("show", f"{commit}:source-import.json"):
                return imports
            if args[:2] == ("cat-file", "blob"):
                return git(*args)
            if args == ("status", "--porcelain"):
                return b""
            raise AssertionError(f"Packaging used a mutable reference: {args}")

        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(package, "git", side_effect=from_snapshot) as read_git,
            patch.object(sys, "argv", ["package.py", "--output", directory]),
        ):
            package.main()
            read_git.assert_any_call("show", f"{commit}:source-import.json")
            receipt = json.loads((Path(directory) / "package-receipt.json").read_text())
            archive = Path(directory) / receipt["archive"]
            self.assertEqual(receipt["commit"], commit)
            self.assertEqual(receipt["sha256"], hashlib.sha256(archive.read_bytes()).hexdigest())
            with zipfile.ZipFile(archive) as bundle:
                for entry in receipt["files"]:
                    self.assertEqual(entry["sha256"], hashlib.sha256(bundle.read(entry["path"])).hexdigest())


if __name__ == "__main__":
    unittest.main()
