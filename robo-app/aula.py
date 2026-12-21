"""Sobe arquivos (aula nova e PDFs atualizados) para o app, a partir de um pacote CRIPTOGRAFADO num branch `pacote-*`.
O pacote tem chave.enc (chave AES criptografada com a chave pública do robô, a mesma do programa) + manifesto.enc + arquivos *.enc.
manifesto = {"novas": [{"curso", "modulo": {"id","titulo","depoisDe"}, "aula": {...}, "arquivo": "x.mp4", "tipo": "video/mp4"}],
             "substituir": [{"curso", "aula": "<id>", "arquivo": "x.pdf", "tipo": "application/pdf"}]}"""
import os, json, subprocess, requests, google.auth, pathlib
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]; BUCKET = os.environ["BUCKET"]; PAC = pathlib.Path("pacote")
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
def H():
    if not cred.valid: cred.refresh(Request())
    return {"Authorization": "Bearer " + cred.token}
FS = f"https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents"
def enc(v):
    if v is None: return {"nullValue": None}
    if isinstance(v, bool): return {"booleanValue": v}
    if isinstance(v, int): return {"integerValue": str(v)}
    if isinstance(v, float): return {"doubleValue": v}
    if isinstance(v, str): return {"stringValue": v}
    if isinstance(v, list): return {"arrayValue": {"values": [enc(x) for x in v]}}
    if isinstance(v, dict): return {"mapValue": {"fields": {k: enc(x) for k, x in v.items()}}}
def dec(v):
    k, x = next(iter(v.items()))
    if k == "nullValue": return None
    if k == "integerValue": return int(x)
    if k == "arrayValue": return [dec(i) for i in x.get("values", [])]
    if k == "mapValue": return {a: dec(b) for a, b in x.get("fields", {}).items()}
    return x
sh = lambda *a: subprocess.run(a, check=True)
cfg = {k: dec(v) for k, v in requests.get(f"{FS}/config_privada/app", headers=H(), timeout=60).json()["fields"].items()}
open("robo.pem", "w").write(cfg["programaChave"])
sh("openssl", "pkeyutl", "-decrypt", "-inkey", "robo.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256", "-in", str(PAC / "chave.enc"), "-out", "k.txt")
def abre(nome):
    partes = sorted(PAC.glob(nome + ".enc*"))
    with open("tmp.enc", "wb") as f:
        for p in partes: f.write(p.read_bytes())
    sh("openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-in", "tmp.enc", "-out", "tmp.bin", "-pass", "file:k.txt")
    return pathlib.Path("tmp.bin")
man = json.loads(abre("manifesto").read_text())
def sobe(arq, caminho, tipo):
    r = requests.post(f"https://storage.googleapis.com/upload/storage/v1/b/{BUCKET}/o", params={"uploadType": "media", "name": caminho},
                      headers={**H(), "Content-Type": tipo}, data=open(arq, "rb"), timeout=1800)
    r.raise_for_status(); print("enviado:", caminho, r.json().get("size"), "bytes")
cursos = {}
def curso(cid):
    if cid not in cursos:
        cursos[cid] = {k: dec(v) for k, v in requests.get(f"{FS}/app_cursos/{cid}", headers=H(), timeout=60).json()["fields"].items()}
    return cursos[cid]
for s in man.get("substituir", []):
    c = curso(s["curso"]); a = next(a for m in c["modulos"] for a in m["aulas"] if a["id"] == s["aula"])
    sobe(abre(s["arquivo"]), a["arquivo"]["caminho"], s["tipo"]); print("  substituído:", a["titulo"])
for n in man.get("novas", []):
    c = curso(n["curso"]); caminho = n["aula"]["arquivo"]["caminho"]
    sobe(abre(n["arquivo"]), caminho, n["tipo"])
    mod = next((m for m in c["modulos"] if m["id"] == n["modulo"]["id"]), None)
    if not mod:
        mod = {"id": n["modulo"]["id"], "titulo": n["modulo"]["titulo"], "aulas": []}
        i = next((k + 1 for k, m in enumerate(c["modulos"]) if m["titulo"] == n["modulo"].get("depoisDe")), len(c["modulos"]))
        c["modulos"].insert(i, mod)
    mod["aulas"] = [a for a in mod["aulas"] if a["id"] != n["aula"]["id"]] + [{**n["aula"], "arquivo": {"provedor": "gcs", "bucket": BUCKET, "caminho": caminho}}]
    c["_mudou"] = True; print("  aula no catálogo:", n["aula"]["titulo"], "→", mod["titulo"])
for cid, c in cursos.items():
    if c.pop("_mudou", False):
        requests.patch(f"{FS}/app_cursos/{cid}?updateMask.fieldPaths=modulos", headers=H(), json={"fields": {"modulos": enc(c["modulos"])}}, timeout=60).raise_for_status()
        print("catálogo gravado:", cid, [m["titulo"] for m in c["modulos"]])
for f in ["robo.pem", "k.txt", "tmp.enc", "tmp.bin"]:
    if os.path.exists(f): os.remove(f)
print("OK")
