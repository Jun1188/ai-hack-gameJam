import importlib.util
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("verify", Path(__file__).with_name("verify-cafe-build.py"))
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)

class ArchiveContract(unittest.TestCase):
    def check(self, *, omit=None, bad=False, duplicate=False, legacy=False):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cafe.zip"
            base = "Cafe_Data/StreamingAssets/CafeLocal/"
            payload = {"model.gguf": b"fake model", "engine/llama-server.exe": b"fake server"}
            manifest = {"normalTextPassed": True, "files": [
                {"path": p, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                for p, data in payload.items()]}
            with zipfile.ZipFile(path, "w") as z:
                for p in ("Cafe.exe", "UnityPlayer.dll", "Cafe_Data/Managed/Assembly-CSharp.dll"):
                    z.writestr(p, "test")
                z.writestr(base + "manifest.json", json.dumps(manifest))
                for p, data in payload.items():
                    if p != omit:
                        z.writestr(base + p, b"x" * len(data) if bad else data)
                if duplicate:
                    z.writestr("Cafe (2).exe", "test")
                if legacy:
                    z.writestr("CafeApiRuntimeSettings.json", "{}")
            if omit or bad or duplicate or legacy:
                with self.assertRaises(AssertionError):
                    verify.verify(path)
            else:
                verify.verify(path)

    def test_complete(self): self.check()
    def test_missing_model(self): self.check(omit="model.gguf")
    def test_missing_server(self): self.check(omit="engine/llama-server.exe")
    def test_hash_mismatch(self): self.check(bad=True)
    def test_duplicate(self): self.check(duplicate=True)
    def test_legacy_credential_asset(self): self.check(legacy=True)

if __name__ == "__main__":
    unittest.main()
