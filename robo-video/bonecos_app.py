#!/usr/bin/env python3
"""Gera os bonecos 3D do app do aluno com o Gemini de imagem do Vertex AI (créditos do Google Cloud).
Fase A = pose inicial de cada exercício (referência de estilo: robo-video/ref-estilo-boneco.png).
Fase B = pose final, desenhada a partir da imagem A (mesmo boneco, mesma câmera).
MODO=lote tenta a Batch Prediction do Vertex (mais barata) e, se não der, cai para chamadas normais.
Saída: PNGs em saida/<id>-a.png e saida/<id>-b.png + relatorio.txt (são imagens públicas do app)."""
import os, sys, json, time, base64, requests, google.auth
from concurrent.futures import ThreadPoolExecutor
from google.auth.transport.requests import Request

P = os.environ["GCP_PROJECT"]; BUCKET = os.environ["BUCKET"]
MODO = os.environ.get("MODO", "lote"); FASES = os.environ.get("FASES", "P").upper()
SO = [x.strip() for x in (os.environ.get("SO") or "").split(",") if x.strip()]
EXTRA = (os.environ.get("EXTRA") or "").strip()
MODELOS = [m.strip() for m in (os.environ.get("MODELOS") or "gemini-3-pro-image,gemini-3.1-flash-image").split(",")]
AQUI = os.path.dirname(os.path.abspath(__file__))
SPEC = [v for v in json.load(open(os.path.join(AQUI, "bonecos_app_spec.json"))) if not SO or v["id"] in SO]
ESTILO = base64.b64encode(open(os.path.join(AQUI, "ref-estilo-boneco.png"), "rb").read()).decode()
os.makedirs("saida", exist_ok=True); rel = []
def log(*a): print(*a, flush=True); rel.append(" ".join(str(x) for x in a))

gc, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
def H():
    if not gc.valid: gc.refresh(Request())
    return {"Authorization": "Bearer " + gc.token}

ESTILO_TXT = ("Create ONE image: a full-body anatomical fitness illustration of ONE man in EXACTLY the same art style and the same character as the "
              "FIRST reference image (semi-realistic hand-drawn 3D illustration, light gray/white skin with clear muscle definition, black baseball cap, "
              "light gray sweatpants with white side stripes, white sneakers, shirtless; highlighted muscles drawn in red with visible fiber texture). "
              "Pure plain WHITE background (#FFFFFF) everywhere. Do NOT draw the floor: no gray ground plane, no gray rectangle, no mat - the man and the equipment stand/lie on invisible ground on pure white, with only a very faint soft shadow under the contact points; NO text, NO labels, NO arrows, NO logos, NO extra people. "
              "Square image. The WHOLE body and the WHOLE equipment fully visible and centered with about 8% empty margin on every side - nothing cropped. "
              "Equipment in neutral gray metal. Anatomy, grip and joint angles must be biomechanically correct, as drawn by a professional physical "
              "education teacher; no limbs merging, bending the wrong way or passing through the body or the equipment.")

def cores(v):
    t = f" MUSCLE COLORS (very important): STRONG saturated red (#D60000) ONLY on: {v['forte']}."
    if v["claro"]: t += f" LIGHT pinkish red (#FF7A7A, clearly paler than the strong red) ONLY on: {v['claro']}."
    t += f" Everything else stays light gray with NO red at all, especially: {v['sem']}."
    return t

def pedido_a(v):
    return (f"{ESTILO_TXT} Camera: {v['view']}. Equipment: {v['equip']}. POSE: {v['A']}{cores(v)} {EXTRA}").strip()
def pedido_b(v):
    return (f"{ESTILO_TXT} The SECOND reference image shows the START position of this same exercise: draw the SAME man, SAME art style, SAME camera angle, "
            f"SAME size and position of the equipment on the canvas, SAME muscle colors - change ONLY the body to the END position. "
            f"IMPORTANT: the END pose must be CLEARLY DIFFERENT from the start image - do NOT copy the start pose. "
            f"Camera: {v['view']}. Equipment: {v['equip']}. END POSE: {v['B']}{cores(v)} {EXTRA}").strip()

def corpo(partes, rotulo):
    return {"contents": [{"role": "user", "parts": partes}], "labels": {"boneco": rotulo},
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": {"aspectRatio": "1:1"}}}
def img(b64): return {"inlineData": {"mimeType": "image/png", "data": b64}}

def pedido_par(v):
    return (f"{ESTILO_TXT.replace('Create ONE image: a full-body anatomical fitness illustration of ONE man', 'Create ONE wide image with TWO PANELS side by side showing the same man twice')} "
            f"LEFT PANEL = START position, RIGHT PANEL = END position. The two panels are separated by a wide empty white gap in the exact middle; "
            f"each figure (with its own copy of the equipment) is centered in its half and fully inside it. EXACTLY ONE man in each panel (two figures in total, never more). "
            f"The man faces the SAME direction in both panels (head on the same side of the image). Same man, same camera angle, same scale and same "
            f"equipment position in both panels; ONLY the body pose changes, and the two poses must be CLEARLY DIFFERENT. "
            f"Camera: {v['view']}. Equipment: {v['equip']}. LEFT (START): {v['A']} RIGHT (END): {v['B']}{cores(v)} {EXTRA}").strip()

def tarefas(fase):
    out = []
    if fase == "P":
        for v in SPEC:
            if v["B"]:
                cp = corpo([img(ESTILO), {"text": pedido_par(v)}], v["id"].replace("-", "_") + "_par")
                cp["generationConfig"]["imageConfig"]["aspectRatio"] = "16:9"; out.append((v["id"] + "-par", cp))
            else: out.append((v["id"] + "-a", corpo([img(ESTILO), {"text": pedido_a(v)}], v["id"].replace("-", "_") + "_a")))
        return out
    for v in SPEC:
        if fase == "A":
            out.append((v["id"] + "-a", corpo([img(ESTILO), {"text": pedido_a(v)}], v["id"].replace("-", "_") + "_a")))
        elif v["B"]:
            fa = f"saida/{v['id']}-a.png"
            if not os.path.exists(fa): fa = os.path.join(AQUI, "bonecos-app", v["id"] + "-a.png")
            if not os.path.exists(fa): log("sem pose A para", v["id"]); continue
            a64 = base64.b64encode(open(fa, "rb").read()).decode()
            out.append((v["id"] + "-b", corpo([img(ESTILO), img(a64), {"text": pedido_b(v)}], v["id"].replace("-", "_") + "_b")))
    return out

def extrair(resp):
    for c in resp.get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            if "inlineData" in p: return p["inlineData"]["data"]

def online(nome, cp):
    for tent in range(6):
        for mod in MODELOS:
            for loc in ("global", "us-central1"):
                host = "aiplatform.googleapis.com" if loc == "global" else f"{loc}-aiplatform.googleapis.com"
                try:
                    r = requests.post(f"https://{host}/v1/projects/{P}/locations/{loc}/publishers/google/models/{mod}:generateContent", headers=H(), json=cp, timeout=600)
                except Exception as e: log(nome, mod, loc, "erro", e); continue
                if not r.ok: log(nome, f"{mod}@{loc}", r.status_code, r.text[:160]); time.sleep(20 if r.status_code == 429 else 4); continue
                b = extrair(r.json())
                if b:
                    open(f"saida/{nome}.png", "wb").write(base64.b64decode(b)); return f"{mod}@{loc}"
        time.sleep(45)
    return None

def lote(lista, fase):
    """Batch Prediction do Vertex. Devolve o conjunto de nomes gerados."""
    pref = f"tmp-bonecos/{os.environ.get('GITHUB_RUN_ID', int(time.time()))}-{fase}"
    linhas = "\n".join(json.dumps({"request": cp}) for _, cp in lista)
    up = requests.post(f"https://storage.googleapis.com/upload/storage/v1/b/{BUCKET}/o", params={"uploadType": "media", "name": pref + "/entrada.jsonl"},
                       headers={**H(), "Content-Type": "application/jsonl"}, data=linhas.encode(), timeout=600)
    if not up.ok: log("lote: falha ao subir entrada", up.status_code, up.text[:200]); return set()
    for loc in ("global", "us-central1"):
        host = "aiplatform.googleapis.com" if loc == "global" else f"{loc}-aiplatform.googleapis.com"
        job = requests.post(f"https://{host}/v1/projects/{P}/locations/{loc}/batchPredictionJobs", headers=H(), json={"displayName": f"bonecos-app-{fase}", "model": f"publishers/google/models/{MODELOS[0]}",
        "inputConfig": {"instancesFormat": "jsonl", "gcsSource": {"uris": [f"gs://{BUCKET}/{pref}/entrada.jsonl"]}},
        "outputConfig": {"predictionsFormat": "jsonl", "gcsDestination": {"outputUriPrefix": f"gs://{BUCKET}/{pref}/saida/"}}}, timeout=120)
        if job.ok: break
        log("lote não aceito em", loc, job.status_code, job.text[:200])
    if not job.ok: return set()
    nome_job = job.json()["name"]; log("lote criado:", nome_job)
    ini = time.time(); estado = ""
    while time.time() - ini < 75 * 60:
        time.sleep(30)
        j = requests.get(f"https://{host}/v1/{nome_job}", headers=H(), timeout=60).json()
        estado = j.get("state", "")
        if estado in ("JOB_STATE_SUCCEEDED", "JOB_STATE_FAILED", "JOB_STATE_CANCELLED", "JOB_STATE_PARTIALLY_SUCCEEDED", "JOB_STATE_EXPIRED"): break
    log("lote terminou:", estado, f"{int(time.time()-ini)} s")
    if estado not in ("JOB_STATE_SUCCEEDED", "JOB_STATE_PARTIALLY_SUCCEEDED"):
        if estado not in ("JOB_STATE_FAILED", "JOB_STATE_CANCELLED", "JOB_STATE_EXPIRED"):
            requests.post(f"https://{host}/v1/{nome_job}:cancel", headers=H(), timeout=60)
        log("lote detalhe:", json.dumps(j.get("error", {}))[:300]); return set()
    feitos = set(); por_rotulo = {cp["labels"]["boneco"]: nome for nome, cp in lista}
    objs = requests.get(f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o", headers=H(), params={"prefix": pref + "/saida/"}, timeout=60).json().get("items", [])
    for o in objs:
        if not o["name"].endswith(".jsonl"): continue
        txt = requests.get(f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o/{requests.utils.quote(o['name'], safe='')}", headers=H(), params={"alt": "media"}, timeout=600).text
        for ln in txt.splitlines():
            if not ln.strip(): continue
            d = json.loads(ln); rot = (d.get("request", {}).get("labels") or {}).get("boneco"); b = extrair(d.get("response") or {})
            if rot in por_rotulo and b:
                open(f"saida/{por_rotulo[rot]}.png", "wb").write(base64.b64decode(b)); feitos.add(por_rotulo[rot])
    for o in requests.get(f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o", headers=H(), params={"prefix": pref + "/"}, timeout=60).json().get("items", []):
        requests.delete(f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o/{requests.utils.quote(o['name'], safe='')}", headers=H(), timeout=60)
    return feitos

for fase in ("P", "A", "B"):
    if fase not in FASES: continue
    lista = tarefas(fase)
    if not lista: continue
    log(f"== fase {fase}: {len(lista)} imagens, modo {MODO}")
    feitos = lote(lista, fase) if MODO == "lote" else set()
    if MODO == "lote": log(f"fase {fase}: {len(feitos)} pelo lote (Batch, ~50% mais barato)")
    resto = [(n, cp) for n, cp in lista if n not in feitos]
    if resto:
        log(f"fase {fase}: {len(resto)} por chamada normal")
        with ThreadPoolExecutor(2) as ex:
            for (n, _), usado in zip(resto, ex.map(lambda t: online(*t), resto)): log(n, "->", usado or "FALHOU")
open("saida/relatorio.txt", "w").write("\n".join(rel))
print("arquivos:", len([f for f in os.listdir("saida") if f.endswith(".png")]))
