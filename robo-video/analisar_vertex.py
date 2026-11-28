#!/usr/bin/env python3
"""Análise de vídeo bruto com o Gemini do Vertex AI (paga com os créditos do Google Cloud).
1) baixa o vídeo da pasta PARA EDITAR (conta robo-repost, só leitura)
2) sobe uma cópia temporária no bucket privado e pede a análise ao Vertex AI (conta robo-app)
3) apaga a cópia e entrega o resultado CRIPTOGRAFADO (o repositório é público)."""
import os, sys, json, time, subprocess, requests, google.auth
from google.auth.transport.requests import Request

P = os.environ["GCP_PROJECT"]; BUCKET = os.environ["BUCKET"]
PASTA = "1bSC7FhynwSAJh02phHqCRlMylqCg0f7T"  # SHIN GI TAI / PARA EDITAR
alvo = os.environ["VIDEO"].strip(); pedido = os.environ["PEDIDO"]
MODELOS = [m.strip() for m in os.environ.get("MODELOS", "gemini-3.8-flash,gemini-3.7-flash,gemini-3.5-flash,gemini-flash-latest").split(",")]

dc, _ = google.auth.load_credentials_from_file(os.environ["DRIVE_CREDS"], scopes=["https://www.googleapis.com/auth/drive.readonly"]); dc.refresh(Request())
gc, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); gc.refresh(Request())
HD = {"Authorization": "Bearer " + dc.token}; HG = {"Authorization": "Bearer " + gc.token}
D = "https://www.googleapis.com/drive/v3/files"

m = requests.get(f"{D}/{alvo}", headers=HD, params={"fields": "id,name,parents,size,mimeType"}, timeout=60)
m = m.json() if m.ok else None
if not m:
    q = f"'{PASTA}' in parents and trashed=false and name contains '{alvo.replace(chr(39), chr(92)+chr(39))}'"
    fs = requests.get(D, headers=HD, params={"q": q, "fields": "files(id,name,parents,size,mimeType)", "orderBy": "modifiedTime desc"}, timeout=60).json().get("files", [])
    if not fs: sys.exit(f"vídeo não encontrado na pasta PARA EDITAR: {alvo}")
    m = fs[0]
if PASTA not in (m.get("parents") or []): sys.exit("só analiso vídeos da pasta PARA EDITAR")
print("baixando:", m["name"], m.get("size"), "bytes", flush=True)
with requests.get(f"{D}/{m['id']}", headers=HD, params={"alt": "media"}, stream=True, timeout=900) as r:
    r.raise_for_status()
    with open("bruto", "wb") as f:
        for ch in r.iter_content(1 << 20): f.write(ch)

# vídeo grande (4K/HEVC) → cópia leve 720p só para a análise (o tempo dos cortes não muda)
arq, mime = "bruto", m.get("mimeType") or "video/mp4"
if os.path.getsize("bruto") > 150 * 1048576 or "quicktime" in mime:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "bruto", "-vf", "scale=-2:720", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
                    "-c:a", "aac", "-b:a", "96k", "leve.mp4"], check=True)
    arq, mime = "leve.mp4", "video/mp4"
obj = f"tmp-analise/{int(time.time())}-{m['id']}.mp4"
with open(arq, "rb") as f:
    requests.post(f"https://storage.googleapis.com/upload/storage/v1/b/{BUCKET}/o", params={"uploadType": "media", "name": obj},
                  headers={**HG, "Content-Type": mime}, data=f, timeout=900).raise_for_status()

corpo = {"contents": [{"role": "user", "parts": [{"fileData": {"mimeType": mime, "fileUri": f"gs://{BUCKET}/{obj}"}}, {"text": pedido}]}],
         "generationConfig": {"temperature": 0.2}}
resp, usado = None, None
try:
    for mod in MODELOS:
        r = requests.post(f"https://aiplatform.googleapis.com/v1/projects/{P}/locations/global/publishers/google/models/{mod}:generateContent",
                          headers=HG, json=corpo, timeout=900)
        if r.ok: resp, usado = r.json(), mod; break
        print("modelo", mod, "falhou:", r.status_code, r.text[:300], flush=True)
finally:
    requests.delete(f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o/{requests.utils.quote(obj, safe='')}", headers=HG, timeout=60)
if not resp: sys.exit("nenhum modelo do Vertex respondeu")
texto = "".join(p.get("text", "") for p in resp["candidates"][0]["content"]["parts"])
print("analisado com", usado, "| tokens:", resp.get("usageMetadata", {}).get("totalTokenCount"), flush=True)

os.makedirs("saida", exist_ok=True)
open("res.json", "w").write(json.dumps({"video": m["name"], "modelo": usado, "texto": texto, "uso": resp.get("usageMetadata")}, ensure_ascii=False))
open("pub.pem", "w").write(os.environ["CHAVE_PUBLICA"].replace("\\n", "\n"))
open("chave.txt", "w").write(os.urandom(32).hex())
subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", "res.json", "-out", "saida/analise.enc", "-pass", "file:chave.txt"], check=True)
subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256",
                "-in", "chave.txt", "-out", "saida/chave.enc"], check=True)
for f in ("res.json", "chave.txt", "bruto"): os.remove(f)
print("ok")
