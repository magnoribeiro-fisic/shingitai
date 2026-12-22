"""Libera acesso manual no app (alunos da consultoria, pagos por fora) — mesma regra do Painel > Alunos > liberar.
Lê robo-app/acesso.enc + acesso-chave.enc (criptografados com a chave pública do robô, pois o repositório é público):
  [{"email", "nome", "cursos": [...], "dias": 365}]
Nunca piora um acesso que já existe (vitalício continua vitalício). Pode rodar de novo sem estragar.
NÃO envia e-mail e não mostra nome/e-mail no log (só a posição na lista)."""
import os, json, re, subprocess, requests, google.auth
from datetime import datetime, timedelta, timezone
from google.auth.transport.requests import Request

P = os.environ["GCP_PROJECT"]
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); cred.refresh(Request())
H = {"Authorization": "Bearer " + cred.token, "x-goog-user-project": P}
BASE = f"projects/{P}/databases/(default)/documents"
FS = f"https://firestore.googleapis.com/v1/{BASE}"
IT = f"https://identitytoolkit.googleapis.com/v1/projects/{P}"
CURSOS = {"iniciantes", "forca", "nutricao"}
def aviso(m): print("::notice::" + m)
def ok(r, oque):
    if not r.ok: raise SystemExit(f"ERRO {oque}: HTTP {r.status_code}")  # sem corpo: pode ter dado do aluno
    return r.json()
def get(doc):
    r = requests.get(f"{FS}/{doc}", headers={"Authorization": H["Authorization"]}, timeout=60)
    return None if r.status_code == 404 else ok(r, "ler").get("fields", {})
def iso(d): return d.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
def data(s): return datetime.fromisoformat(re.sub(r"(\.\d{1,6})\d*", r"\1", s).replace("Z", "+00:00"))
def valido(a):
    f = (a or {}).get("mapValue", {}).get("fields", {})
    if f.get("status", {}).get("stringValue") != "ativo": return False, None
    t = f.get("ate", {}).get("timestampValue")
    return (True, None) if not t else (data(t) > datetime.now(timezone.utc), data(t))

chave = get("config_privada/app")["programaChave"]["stringValue"]
try:
    with open("/tmp/robo.pem", "w") as f: f.write(chave)
    O = ["-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256"]
    subprocess.run(["openssl", "pkeyutl", "-decrypt", "-inkey", "/tmp/robo.pem", *O, "-in", "robo-app/acesso-chave.enc", "-out", "/tmp/k.txt"], check=True)
    lista = json.loads(subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-in", "robo-app/acesso.enc", "-pass", "file:/tmp/k.txt"], check=True, capture_output=True).stdout)
finally:
    for f in ("/tmp/robo.pem", "/tmp/k.txt"):
        if os.path.exists(f): os.remove(f)

for i, al in enumerate(lista, 1):
    email, nome, dias = al["email"].strip().lower(), al["nome"].strip(), int(al["dias"])
    assert dias > 0 and al["cursos"] and set(al["cursos"]) <= CURSOS
    us = ok(requests.post(f"{IT}/accounts:lookup", headers=H, json={"email": [email]}, timeout=60), "procurar conta").get("users")
    uid = us[0]["localId"] if us else ok(requests.post(f"{IT}/accounts", headers=H, json={"email": email, "displayName": nome}, timeout=60), "criar conta")["localId"]
    doc = get(f"app_alunos/{uid}"); novo = doc is None; doc = doc or {}
    agora = datetime.now(timezone.utc); fim = agora + timedelta(days=dias)
    atuais = doc.get("acessos", {}).get("mapValue", {}).get("fields", {})
    campos = {"email": {"stringValue": email}, "nome": {"stringValue": nome}, "atualizadoEm": {"timestampValue": iso(agora)}}
    mask = list(campos); acessos = {}
    for c in al["cursos"]:
        v, ate = valido(atuais.get(c))
        if v and (ate is None or ate >= fim - timedelta(days=7)): continue  # já tem igual ou melhor
        acessos[c] = {"mapValue": {"fields": {"status": {"stringValue": "ativo"}, "origem": {"stringValue": "manual"}, "ofertaId": {"nullValue": None},
            "ref": {"nullValue": None}, "desde": {"timestampValue": iso(agora)}, "ate": {"timestampValue": iso(fim)}}}}
        mask.append(f"acessos.{c}")
    if acessos: campos["acessos"] = {"mapValue": {"fields": acessos}}
    if novo:
        campos |= {"criadoEm": {"timestampValue": iso(agora)}, "senhaDefinida": {"booleanValue": False}}; mask += ["criadoEm", "senhaDefinida"]
    ok(requests.post(f"{FS}:commit", headers={"Authorization": H["Authorization"]}, timeout=60, json={"writes": [{
        "update": {"name": f"{BASE}/app_alunos/{uid}", "fields": campos}, "updateMask": {"fieldPaths": mask}}]}), "gravar")
    # confere lendo de volta
    f = get(f"app_alunos/{uid}"); ac = f["acessos"]["mapValue"]["fields"]; saida = []
    for c in al["cursos"]:
        v, ate = valido(ac.get(c)); saida.append(f"{c}={'ATIVO' if v else 'SEM ACESSO'} ate {ate:%d/%m/%Y}" if ate else f"{c}={'ATIVO vitalicio' if v else 'SEM ACESSO'}")
    aviso(f"aluno {i}: conta {'ja existia' if us else 'criada'} · senha definida={f.get('senhaDefinida', {}).get('booleanValue')} · " + " · ".join(saida))
aviso(f"FIM: {len(lista)} aluno(s)")
