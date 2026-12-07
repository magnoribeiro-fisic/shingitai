#!/usr/bin/env python3
"""Narração com voz de IA (Google Cloud Text-to-Speech, créditos do Google Cloud).
LINHAS = JSON com a lista de frases; gera uma faixa WAV por frase. Saída criptografada (repositório público)."""
import os, json, base64, subprocess, requests, google.auth
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]
linhas = json.loads(os.environ["LINHAS"]); voz = os.environ.get("VOZ") or "pt-BR-Chirp3-HD-Fenrir"
vel = float(os.environ.get("VELOCIDADE") or 1.08)
gc, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); gc.refresh(Request())
H = {"Authorization": "Bearer " + gc.token, "x-goog-user-project": P}
os.makedirs("saida", exist_ok=True); os.makedirs("voz", exist_ok=True)
for i, t in enumerate(linhas):
    r = requests.post("https://texttospeech.googleapis.com/v1/text:synthesize", headers=H, timeout=120,
                      json={"input": {"text": t}, "voice": {"languageCode": voz[:5], "name": voz},
                            "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 44100, "speakingRate": vel}})
    if not r.ok: raise SystemExit(f"linha {i} falhou: {r.status_code} {r.text[:300]}")
    open(f"voz/l{i:02d}.wav", "wb").write(base64.b64decode(r.json()["audioContent"])); print("ok", i, t, flush=True)
open("pub.pem", "w").write(os.environ["CHAVE_PUBLICA"].replace("\\n", "\n"))
open("chave.txt", "w").write(os.urandom(32).hex())
subprocess.run("tar czf pacote.tgz voz", shell=True, check=True)
subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", "pacote.tgz", "-out", "saida/voz.enc", "-pass", "file:chave.txt"], check=True)
subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256",
                "-in", "chave.txt", "-out", "saida/chave.enc"], check=True)
subprocess.run("rm -rf chave.txt pacote.tgz voz", shell=True)
