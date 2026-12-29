import hashlib, json, pathlib, socket, subprocess, time, urllib.request, urllib.error, secrets, sys, re
root = pathlib.Path(sys.argv[1]).resolve()
engine = root / "engine" / "llama-server.exe"
model = root / "model.gguf"
expected = "67d1659bfe71b89d50b45a4ad1a9e5b997e5bb16ce5da66a6a6167abd569e9e2"
with model.open("rb") as f:
    assert hashlib.file_digest(f, "sha256").hexdigest() == expected
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]
token = secrets.token_hex(16)
base = f"http://127.0.0.1:{port}"
headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
args = [str(engine), "-m", str(model), "--host", "127.0.0.1", "--port", str(port), "-c", "4096", "-ngl", "0", "-t", "8", "--parallel", "1", "--jinja", "--reasoning-budget", "0", "--no-warmup", "--api-key", token]
def request(path, payload=None, timeout=5):
    req=urllib.request.Request(base+path, headers=headers, data=None if payload is None else json.dumps(payload).encode())
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)
p = subprocess.Popen(args, cwd=engine.parent, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
samples=[]
try:
    deadline=time.time()+240
    while time.time()<deadline:
        if p.poll() is not None: raise RuntimeError("Local inference server quit")
        try:
            if request("/health").get("status")=="ok": break
        except (urllib.error.URLError, OSError, ValueError): time.sleep(.5)
    else: raise RuntimeError("Local inference server health check timed out")
    for prompt in ["Answer in Korean in one sentence as a cafe customer: please recommend a sweet drink.", "Answer in Korean as a cafe customer: I would like a warm drink."]:
        t=time.monotonic()
        result=request("/v1/chat/completions", {"messages":[{"role":"system","content":"Return only a JSON object with key speech containing one natural Korean sentence."},{"role":"user","content":prompt}],"temperature":0.2,"max_tokens":100,"response_format":{"type":"json_object"},"chat_template_kwargs":{"enable_thinking":False}}, timeout=300)
        choice=result["choices"][0]
        reply=json.loads(choice["message"]["content"])
        assert choice["finish_reason"]=="stop" and isinstance(reply["speech"],str) and re.search(r"[\uac00-\ud7a3]",reply["speech"]), "Expected completed Korean JSON speech"
        samples.append({"passed":True,"elapsed_seconds":round(time.monotonic()-t,2)})
finally:
    p.terminate()
    try: p.wait(timeout=10)
    except subprocess.TimeoutExpired: p.kill(); p.wait()
files=[]
for file in sorted(root.rglob("*")):
    if file.is_file() and file.name not in ("manifest.json",) and not file.name.endswith(".partial"):
        with file.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
        files.append({"path":file.relative_to(root).as_posix(),"sha256":digest,"bytes":file.stat().st_size})
manifest={"engine":"llama.cpp b12125 Windows CPU x64","model":"Qwen3-VL-8B-Instruct Q4_K_M (official f982a075)","modelFile":"model.gguf","modelSha256":expected,"modelBytes":model.stat().st_size,"platform":"Windows x64","testedAt":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"normalTextPassed":True,"samples":samples,"sources":["https://github.com/ggml-org/llama.cpp/releases/download/b12125/llama-b12125-bin-win-cpu-x64.zip","https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct-GGUF/blob/f982a07559d4a2f6c8744d840bf6fccab30eea96/Qwen3VL-8B-Instruct-Q4_K_M.gguf"],"files":files}
(root/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
print("LOCAL_MODEL_SMOKE_PASSED", samples, "verified files",len(files))
