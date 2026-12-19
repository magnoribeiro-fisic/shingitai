#!/usr/bin/env python3
"""Gera imagens (bonecos 3D etc.) com o Gemini de imagem do Vertex AI — paga com os créditos do Google Cloud.
Entradas de referência: arquivos da pasta PARA EDITAR (conta robo-repost, só leitura) e, opcionalmente,
quadros recortados de um vídeo dessa pasta (QUADROS="idDoVideo@segundos@x1,y1,x2,y2;...").
Saída: PNGs CRIPTOGRAFADOS (o repositório é público)."""
import os, sys, json, base64, subprocess, requests, google.auth
from google.auth.transport.requests import Request

P = os.environ["GCP_PROJECT"]; PASTA = "1bSC7FhynwSAJh02phHqCRlMylqCg0f7T"
pedido = os.environ["PEDIDO"]; n = max(1, min(4, int(os.environ.get("N") or 1)))
MODELOS = [m.strip() for m in (os.environ.get("MODELOS") or "gemini-3-pro-image,gemini-3.1-flash-image").split(",")]
dc, _ = google.auth.load_credentials_from_file(os.environ["DRIVE_CREDS"], scopes=["https://www.googleapis.com/auth/drive.readonly"]); dc.refresh(Request())
gc, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); gc.refresh(Request())
HD = {"Authorization": "Bearer " + dc.token}; HG = {"Authorization": "Bearer " + gc.token}
D = "https://www.googleapis.com/drive/v3/files"

def baixar(fid, destino):
    m = requests.get(f"{D}/{fid}", headers=HD, params={"fields": "id,name,parents,mimeType"}, timeout=60)
    if not m.ok: sys.exit(f"arquivo não encontrado: {fid}")
    m = m.json()
    if PASTA not in (m.get("parents") or []): sys.exit("só uso arquivos da pasta PARA EDITAR")
    with requests.get(f"{D}/{fid}", headers=HD, params={"alt": "media"}, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(destino, "wb") as f:
            for ch in r.iter_content(1 << 20): f.write(ch)
    return m

partes = []
for i, fid in enumerate([x.strip() for x in (os.environ.get("IMAGENS") or "").split(",") if x.strip()]):
    m = baixar(fid, f"ref{i}")
    print("referência:", m["name"], flush=True)
    partes.append({"inlineData": {"mimeType": m["mimeType"], "data": base64.b64encode(open(f"ref{i}", "rb").read()).decode()}})
for fp in [x.strip() for x in (os.environ.get("ARQUIVOS") or "").split(",") if x.strip()]:
    if ".." in fp or fp.startswith("/"): sys.exit("caminho inválido")
    mt = "image/webp" if fp.endswith(".webp") else "image/jpeg" if fp.endswith((".jpg", ".jpeg")) else "image/png"
    print("referência do repositório:", fp, flush=True)
    partes.append({"inlineData": {"mimeType": mt, "data": base64.b64encode(open(fp, "rb").read()).decode()}})
videos = {}
for j, q in enumerate([x for x in (os.environ.get("QUADROS") or "").split(";") if x.strip()]):
    vid, t, caixa = q.split("@")
    if vid not in videos: baixar(vid, f"v{len(videos)}"); videos[vid] = f"v{len(videos)}"
    x1, y1, x2, y2 = [int(v) for v in caixa.split(",")]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", t, "-i", videos[vid], "-frames:v", "1",
                    "-vf", f"crop={x2-x1}:{y2-y1}:{x1}:{y1}", f"q{j}.png"], check=True)
    print("quadro:", t, "s", caixa, flush=True)
    partes.append({"inlineData": {"mimeType": "image/png", "data": base64.b64encode(open(f"q{j}.png", "rb").read()).decode()}})
partes.append({"text": pedido})

corpo = {"contents": [{"role": "user", "parts": partes}],
         "generationConfig": {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": {"aspectRatio": os.environ.get("PROPORCAO") or "2:3", **({"imageSize": os.environ["TAMANHO"]} if os.environ.get("TAMANHO") else {})}}}
os.makedirs("saida", exist_ok=True); feitas = 0; usado = None
for k in range(n):
    for mod in MODELOS:
        for loc in ("global", "us-central1"):
            host = "aiplatform.googleapis.com" if loc == "global" else f"{loc}-aiplatform.googleapis.com"
            r = requests.post(f"https://{host}/v1/projects/{P}/locations/{loc}/publishers/google/models/{mod}:generateContent", headers=HG, json=corpo, timeout=600)
            if not r.ok:
                print(f"{mod}@{loc} falhou: {r.status_code} {r.text[:250]}", flush=True); continue
            imgs = [p["inlineData"]["data"] for c in r.json().get("candidates", []) for p in c.get("content", {}).get("parts", []) if "inlineData" in p]
            if not imgs: print(f"{mod}@{loc} sem imagem na resposta", flush=True); continue
            open(f"img{k}.png", "wb").write(base64.b64decode(imgs[0])); usado = f"{mod}@{loc}"; feitas += 1; break
        else: continue
        break
print("imagens:", feitas, "| modelo:", usado, flush=True)
if not feitas:
    for ver in ("v1beta1",):
        pt = None; nomes = []
        while True:
            r = requests.get(f"https://aiplatform.googleapis.com/{ver}/publishers/google/models", headers={**HG, "x-goog-user-project": P}, params={"pageSize": 300, **({"pageToken": pt} if pt else {})}, timeout=60)
            if not r.ok: print("listar falhou", r.status_code, r.text[:200]); break
            j = r.json(); nomes += [m["name"].split("/")[-1] for m in j.get("publisherModels", [])]; pt = j.get("nextPageToken")
            if not pt: break
        print("modelos com image/gemini-3:", sorted(x for x in nomes if "image" in x or "gemini-3" in x or "imagen" in x))
    sys.exit("nenhuma imagem gerada")

open("pub.pem", "w").write(os.environ["CHAVE_PUBLICA"].replace("\\n", "\n"))
open("chave.txt", "w").write(os.urandom(32).hex())
subprocess.run("tar czf pacote.tgz img*.png", shell=True, check=True)
subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", "pacote.tgz", "-out", "saida/imagens.enc", "-pass", "file:chave.txt"], check=True)
subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256",
                "-in", "chave.txt", "-out", "saida/chave.enc"], check=True)
open("saida/modelo.txt", "w").write(usado)
subprocess.run("rm -f chave.txt pacote.tgz img*.png ref* q*.png v*", shell=True)
print("ok")
