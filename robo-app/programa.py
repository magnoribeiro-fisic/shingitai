"""Programa de treino semanal do app (fica só no Firestore, nunca em texto aberto no repositório público).
ACAO=ver    -> entrega (criptografado com CHAVE_PUBLICA) títulos das aulas + texto dos PDFs de treino, no branch programa-<run>.
               Também cria (uma vez) o par de chaves do robô: a privada fica em config_privada/app.programaChave.
ACAO=gravar -> lê robo-app/programa.enc + programa-chave.enc (criptografados com a chave pública do robô) e grava
               o campo `programa` em app_cursos/{curso}."""
import os, json, subprocess, requests, google.auth, pathlib
from google.auth.transport.requests import Request

P = os.environ["GCP_PROJECT"]; ACAO = os.environ["ACAO"]
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
def call(m, u, **kw):
    if not cred.valid: cred.refresh(Request())
    r = requests.request(m, u, headers={"Authorization": "Bearer " + cred.token}, timeout=120, **kw)
    if r.status_code >= 300 and r.status_code != 404: raise RuntimeError(r.text[:500])
    return r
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
def doc(path):
    r = call("GET", f"{FS}/{path}")
    return {k: dec(v) for k, v in r.json().get("fields", {}).items()} if r.status_code == 200 else None
sh = lambda *a: subprocess.run(a, check=True)

if ACAO == "ver":
    out = pathlib.Path("saida"); out.mkdir(exist_ok=True); tmp = pathlib.Path("tmp"); tmp.mkdir(exist_ok=True)
    cfg = doc("config_privada/app") or {}
    if not cfg.get("programaChave"):
        sh("openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:4096", "-out", "tmp/robo.pem")
        call("PATCH", f"{FS}/config_privada/app?updateMask.fieldPaths=programaChave", json={"fields": {"programaChave": enc(open("tmp/robo.pem").read())}})
        cfg["programaChave"] = open("tmp/robo.pem").read()
    open("tmp/robo.pem", "w").write(cfg["programaChave"])
    sh("openssl", "pkey", "-in", "tmp/robo.pem", "-pubout", "-out", "saida/robo-publica.pem")
    rel = {}
    for cid in ["iniciantes", "forca"]:
        c = doc(f"app_cursos/{cid}")
        if not c: continue
        rel[cid] = {"modulos": [{"titulo": m["titulo"], "aulas": [{"id": a["id"], "titulo": a["titulo"], "tipo": a["tipo"], "duracao": a.get("duracao")} for a in m["aulas"]]} for m in c.get("modulos", [])], "programaAtual": c.get("programa")}
        for m in c.get("modulos", []):
            for a in m["aulas"]:
                if a["tipo"] != "pdf" or not a.get("arquivo"): continue
                ar = a["arquivo"]; dst = tmp / (a["id"] + ".pdf")
                sh("gcloud", "storage", "cp", "-q", f"gs://{ar['bucket']}/{ar['caminho']}", str(dst))
                subprocess.run(["pdftotext", "-layout", str(dst), str(dst) + ".txt"], check=False)
                a2 = next(x for mm in rel[cid]["modulos"] for x in mm["aulas"] if x["id"] == a["id"])
                a2["texto"] = open(str(dst) + ".txt").read() if os.path.exists(str(dst) + ".txt") else ""
    json.dump(rel, open("tmp/rel.json", "w"), ensure_ascii=False, indent=1)
    sh("openssl", "rand", "-hex", "32", "-out", "tmp/k.txt")
    sh("openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", "tmp/rel.json", "-out", "saida/rel.enc", "-pass", "file:tmp/k.txt")
    open("tmp/pub.pem", "w").write(os.environ["CHAVE_PUBLICA"])
    sh("openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "tmp/pub.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256", "-in", "tmp/k.txt", "-out", "saida/chave.enc")
    print("OK ver")

elif ACAO == "gravar":
    cfg = doc("config_privada/app"); open("robo.pem", "w").write(cfg["programaChave"])
    sh("openssl", "pkeyutl", "-decrypt", "-inkey", "robo.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256", "-in", "robo-app/programa-chave.enc", "-out", "k.txt")
    sh("openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-in", "robo-app/programa.enc", "-out", "prog.json", "-pass", "file:k.txt")
    prog = json.load(open("prog.json"))
    for cid, pr in prog.items():
        call("PATCH", f"{FS}/app_cursos/{cid}?updateMask.fieldPaths=programa", json={"fields": {"programa": enc(pr)}}).raise_for_status()
        print("programa gravado:", cid, len(pr.get("semanas", [])), "semana(s)")
    for f in ["robo.pem", "k.txt", "prog.json"]: os.remove(f)
