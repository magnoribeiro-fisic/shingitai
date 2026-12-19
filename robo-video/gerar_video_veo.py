#!/usr/bin/env python3
"""Anima um boneco 3D (imagem -> vídeo) com o Veo no Vertex AI — paga com os créditos do Google Cloud.
Entrada: IMAGEM = caminho de um PNG/JPG do próprio repositório (branch atual). Saída: MP4 CRIPTOGRAFADO."""
import os, sys, time, json, base64, subprocess, requests, google.auth
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]; pedido = os.environ["PEDIDO"]; img = os.environ["IMAGEM"]
if ".." in img or img.startswith("/"): sys.exit("caminho inválido")
MODELOS = [m.strip() for m in (os.environ.get("MODELOS") or "veo-3.1-fast-generate-001,veo-3.1-generate-001,veo-3.0-fast-generate-001").split(",")]
dur = int(os.environ.get("DURACAO") or 6)
gc, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); gc.refresh(Request())
H = {"Authorization": "Bearer " + gc.token}
mt = "image/jpeg" if img.endswith((".jpg", ".jpeg")) else "image/png"
corpo = {"instances": [{"prompt": pedido, "image": {"bytesBase64Encoded": base64.b64encode(open(img, "rb").read()).decode(), "mimeType": mt}}],
         "parameters": {"aspectRatio": "9:16", "durationSeconds": dur, "sampleCount": 1, "generateAudio": False, "personGeneration": "allow_adult", "resolution": "1080p"}}
base = f"https://us-central1-aiplatform.googleapis.com/v1/projects/{P}/locations/us-central1/publishers/google/models"
video = None; usado = None
for mod in MODELOS:
    c = dict(corpo); c["parameters"] = dict(corpo["parameters"])
    for tentativa in range(2):
        r = requests.post(f"{base}/{mod}:predictLongRunning", headers=H, json=c, timeout=120)
        if not r.ok:
            print(mod, "falhou:", r.status_code, r.text[:300], flush=True)
            if "resolution" in r.text or "generateAudio" in r.text: c["parameters"].pop("resolution", None); c["parameters"].pop("generateAudio", None); continue
            break
        op = r.json()["name"]; print(mod, "operação", op, flush=True)
        for _ in range(90):
            time.sleep(10)
            q = requests.post(f"{base}/{mod}:fetchPredictOperation", headers=H, json={"operationName": op}, timeout=60).json()
            if q.get("done"):
                if "error" in q: print("erro:", q["error"], flush=True); break
                vids = q.get("response", {}).get("videos", [])
                if vids and vids[0].get("bytesBase64Encoded"): video = base64.b64decode(vids[0]["bytesBase64Encoded"]); usado = mod
                else: print("sem vídeo:", json.dumps(q)[:400], flush=True)
                break
        break
    if video: break
if not video: sys.exit("nenhum vídeo gerado")
print("ok", usado, len(video), flush=True)
os.makedirs("saida", exist_ok=True); open("v.mp4", "wb").write(video)
open("pub.pem", "w").write(os.environ["CHAVE_PUBLICA"].replace("\\n", "\n")); open("chave.txt", "w").write(os.urandom(32).hex())
subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", "v.mp4", "-out", "saida/video.enc", "-pass", "file:chave.txt"], check=True)
subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256", "-in", "chave.txt", "-out", "saida/chave.enc"], check=True)
open("saida/modelo.txt", "w").write(usado); subprocess.run("rm -f chave.txt v.mp4", shell=True)
