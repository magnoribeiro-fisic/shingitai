#!/usr/bin/env python3
"""Gera vídeo curto com o Veo (Vertex AI), pago com os créditos do Google Cloud. Saída criptografada."""
import os, sys, json, base64, subprocess, time, requests, google.auth
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]; LOC = "us-central1"
MODELOS = [m.strip() for m in (os.environ.get("MODELOS") or "veo-3.1-generate-001,veo-3.1-fast-generate-001").split(",") if m.strip()]
gc, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); gc.refresh(Request())
HG = {"Authorization": "Bearer " + gc.token}
arqs = [x.strip() for x in (os.environ.get("ENTRADA") or "").split(",") if x.strip()]
imgs = [{"bytesBase64Encoded": base64.b64encode(open(a, "rb").read()).decode(), "mimeType": "image/png"} for a in arqs]
inst = {"prompt": os.environ["PEDIDO"]}
if imgs: inst["image"] = imgs[0]
if len(imgs) > 1: inst["lastFrame"] = imgs[1]
par = {"aspectRatio": os.environ.get("PROPORCAO") or "9:16", "durationSeconds": int(os.environ.get("DURACAO") or 6),
       "sampleCount": int(os.environ.get("N") or 1), "generateAudio": False, "resolution": "1080p"}
if os.environ.get("NEGATIVO"): par["negativePrompt"] = os.environ["NEGATIVO"]
os.makedirs("saida", exist_ok=True); usado = None; vids = []
for mod in MODELOS:
    base = f"https://{LOC}-aiplatform.googleapis.com/v1/projects/{P}/locations/{LOC}/publishers/google/models/{mod}"
    p2 = dict(par)
    for _ in range(2):
        r = requests.post(base + ":predictLongRunning", headers=HG, json={"instances": [inst], "parameters": p2}, timeout=120)
        if r.ok: break
        print(f"{mod} falhou: {r.status_code} {r.text[:400]}", flush=True); p2.pop("resolution", None)
    if not r.ok: continue
    op = r.json()["name"]; print("operação", mod, flush=True); t0 = time.time(); res = None
    while time.time() - t0 < 1500:
        time.sleep(15)
        q = requests.post(base + ":fetchPredictOperation", headers=HG, json={"operationName": op}, timeout=120)
        if q.ok and q.json().get("done"): res = q.json(); break
    if not res or "error" in res: print("erro", json.dumps(res)[:500] if res else "timeout", flush=True); continue
    vids = [v["bytesBase64Encoded"] for v in res.get("response", {}).get("videos", []) if v.get("bytesBase64Encoded")]
    if vids: usado = mod; break
    print("sem vídeo:", json.dumps(res)[:600], flush=True)
if not vids: sys.exit("nenhum vídeo gerado")
for k, v in enumerate(vids): open(f"vid{k}.mp4", "wb").write(base64.b64decode(v))
print("vídeos:", len(vids), "| modelo:", usado, flush=True)
open("pub.pem", "w").write(os.environ["CHAVE_PUBLICA"].replace("\\n", "\n")); open("chave.txt", "w").write(os.urandom(32).hex())
subprocess.run("tar czf pacote.tgz vid*.mp4", shell=True, check=True)
subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", "pacote.tgz", "-out", "saida/imagens.enc", "-pass", "file:chave.txt"], check=True)
subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256", "-in", "chave.txt", "-out", "saida/chave.enc"], check=True)
open("saida/modelo.txt", "w").write(usado); subprocess.run("rm -f chave.txt pacote.tgz vid*.mp4", shell=True); print("ok")
