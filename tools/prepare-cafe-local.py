"""Restore the official, pinned Windows CPU inference payload and run the local smoke test."""
import hashlib
import pathlib
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1] / "ai-hack-test" / "LocalInference"
ENGINE_URL = "https://github.com/ggml-org/llama.cpp/releases/download/b12125/llama-b12125-bin-win-cpu-x64.zip"
ENGINE_HASH = "968091ccb8c230e0cf7e0eed386310703bebae4a4fd4375f0c57db53958307d8"
MODEL_URL = "https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct-GGUF/resolve/f982a07559d4a2f6c8744d840bf6fccab30eea96/Qwen3VL-8B-Instruct-Q4_K_M.gguf"
MODEL_HASH = "67d1659bfe71b89d50b45a4ad1a9e5b997e5bb16ce5da66a6a6167abd569e9e2"
def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()
def download(url, path, expected):
    if path.exists():
        if digest(path) != expected:
            raise RuntimeError(f"Existing {path.name} does not match the pinned hash; keep it separate.")
        return
    partial = path.with_suffix(path.suffix + ".partial")
    with urllib.request.urlopen(url, timeout=90) as response, partial.open("wb") as out:
        shutil.copyfileobj(response, out, 1024*1024)
    if digest(partial) != expected:
        raise RuntimeError(f"Downloaded {path.name} failed SHA256 verification")
    partial.replace(path)
def main():
    if sys.platform != "win32":
        raise SystemExit("The pinned inference engine requires Windows x64.")
    ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        archive = pathlib.Path(tmp) / "llama.zip"
        download(ENGINE_URL, archive, ENGINE_HASH)
        engine = ROOT / "engine"
        engine.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive) as z:
            for item in z.infolist():
                target = (engine / item.filename).resolve()
                if not target.is_relative_to(engine.resolve()):
                    raise RuntimeError("Unsafe engine archive path")
                if item.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                expected = hashlib.sha256(z.read(item)).hexdigest()
                if target.exists():
                    if digest(target) != expected:
                        raise RuntimeError(f"Existing engine file differs: {item.filename}")
                else:
                    with z.open(item) as src, target.open("xb") as out:
                        shutil.copyfileobj(src, out)
    download(MODEL_URL, ROOT / "model.gguf", MODEL_HASH)
    if (ROOT / "model.gguf").stat().st_size != 5027784800:
        raise RuntimeError("Unexpected model size")
    license_path = ROOT / "QWEN-LICENSE.txt"
    if not license_path.exists():
        urllib.request.urlretrieve("https://www.apache.org/licenses/LICENSE-2.0.txt", license_path)
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("verify-local-model.py")), str(ROOT)], check=True)
if __name__ == "__main__":
    main()
