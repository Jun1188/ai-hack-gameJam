"""Verify a Windows release ZIP without extracting it or printing its entries' contents."""
import hashlib
import json
import sys
import zipfile

def verify(path):
    with zipfile.ZipFile(path) as z:
        names = {name: z.getinfo(name) for name in z.namelist()}
        manifests = [name for name in names if name.endswith("/Cafe_Data/StreamingAssets/CafeLocal/manifest.json")
                     or name == "Cafe_Data/StreamingAssets/CafeLocal/manifest.json"]
        assert len(manifests) == 1, "Expected exactly one CafeLocal manifest"
        manifest = manifests[0]
        base = manifest.removesuffix("manifest.json")
        root = base.removesuffix("Cafe_Data/StreamingAssets/CafeLocal/")
        for path in ("Cafe.exe", "UnityPlayer.dll", "Cafe_Data/Managed/Assembly-CSharp.dll"):
            assert root + path in names, f"Missing executable/build file: {path}"
        contents = json.loads(z.read(manifest))
        assert contents.get("normalTextPassed"), "Local inference was not marked tested"
        listed = contents.get("files", [])
        assert any(x["path"] == "model.gguf" for x in listed), "Manifest has no model"
        assert any(x["path"] == "engine/llama-server.exe" for x in listed), "Manifest has no server"
        for info in listed:
            entry = base + info["path"]
            assert entry in names, f"Missing payload: {info['path']}"
            assert names[entry].file_size == info["bytes"], f"Wrong size: {info['path']}"
            with z.open(entry) as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            assert digest.lower() == info["sha256"].lower(), f"Wrong SHA256: {info['path']}"
        assert not any(" (2)." in name for name in names), "Duplicate Drive generated filenames"
        assert not any(name.endswith(("CafeApiRuntimeSettings.json", "CafeChatApiKey.txt")) for name in names), "Legacy credential resource"
        print(f"Verified {len(listed)} payload files, executable and no duplicate names.")

if __name__ == "__main__":
    verify(sys.argv[1])
