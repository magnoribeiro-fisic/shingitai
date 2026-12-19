#!/usr/bin/env python3
"""Robo Instagram (feed do @magno.riibeiro) -> RASCUNHO no TikTok @magno.ribeiro (SHIN GI TAI). Sem IA, R$0.
O video vai para a caixa de entrada do TikTok (modo Upload / video.upload): o Magno abre a notificacao no app,
escreve a legenda, coloca musica se quiser e publica. A API do TikTok nao leva legenda no modo rascunho.
Sem segredos no GitHub: login no Google por Workload Identity Federation; chaves do TikTok no Firestore
config_privada/tiktok (CLIENT_KEY, CLIENT_SECRET digitados pelo Magno; ACCESS/REFRESH_TOKEN gravados pelo robo).
Controle: Firestore shingitai_tiktok/{id_do_post_no_instagram} (status enviado / erro / sem_video).
Uso: python tiktok.py                 -> envia 1 video novo do feed como rascunho
     python tiktok.py autorizar CODE  -> troca o codigo do login do TikTok pelos tokens"""
import os, sys, math, time, datetime, subprocess, tempfile, requests
import google.auth
from google.auth.transport.requests import Request

G = 'https://graph.facebook.com/v24.0'
TT = 'https://open.tiktokapis.com/v2'
REDIRECT = 'https://magnoribeiro-fisic.github.io/shingitai/tiktok/callback.html'
RIB = '17841461785918428'  # @magno.riibeiro
cr, _proj = google.auth.default(scopes=['https://www.googleapis.com/auth/datastore'])
cr.refresh(Request())
PROJ = os.environ.get('GCP_PROJECT') or _proj
FB = f'https://firestore.googleapis.com/v1/projects/{PROJ}/databases/(default)/documents'
FH = {'Authorization': 'Bearer ' + cr.token}
WORK = tempfile.mkdtemp()


def doc(path):
    r = requests.get(f'{FB}/{path}', headers=FH, timeout=60)
    if r.status_code == 404: return {}
    r.raise_for_status()
    return {k: next(iter(v.values())) for k, v in r.json().get('fields', {}).items()}


def gravar(path, **campos):
    f = {k: ({'booleanValue': v} if isinstance(v, bool) else {'stringValue': str(v)}) for k, v in campos.items()}
    r = requests.patch(f'{FB}/{path}', headers=FH, params=[('updateMask.fieldPaths', k) for k in campos],
                       json={'fields': f}, timeout=60)
    r.raise_for_status()


CFG = doc('config_privada/tiktok')
META = doc('config_privada/repost_brap')['META_ACCESS_TOKEN']


def token_tiktok(**form):
    form.update(client_key=CFG['CLIENT_KEY'], client_secret=CFG['CLIENT_SECRET'])
    r = requests.post(f'{TT}/oauth/token/', data=form, timeout=60,
                      headers={'Content-Type': 'application/x-www-form-urlencoded'}).json()
    if 'access_token' not in r: raise RuntimeError(f'TikTok recusou o login: {r}')
    gravar('config_privada/tiktok', ACCESS_TOKEN=r['access_token'], REFRESH_TOKEN=r['refresh_token'],
           OPEN_ID=r.get('open_id', ''), SCOPE=r.get('scope', ''),
           RENOVADO_EM=datetime.datetime.now(datetime.timezone.utc).isoformat())
    return r['access_token']


def g(path, **p):
    p['access_token'] = META
    r = requests.get(f'{G}/{path}', params=p, timeout=60).json()
    if 'error' in r: raise RuntimeError(r['error'])
    return r


def baixar(src):
    dest = f'{WORK}/{src["id"]}.mp4'
    if src.get('media_url'):
        with requests.get(src['media_url'], stream=True, timeout=300) as r:
            r.raise_for_status()
            with open(dest, 'wb') as f:
                for c in r.iter_content(1 << 20): f.write(c)
    else:  # audio licenciado: a API nao entrega media_url
        subprocess.run(['yt-dlp', '-q', '-f', 'bv*+ba/b', '--merge-output-format', 'mp4', '-o', dest,
                        src['permalink']], check=True)
    if os.path.getsize(dest) < 60e6: return dest
    out = f'{WORK}/{src["id"]}_ok.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', dest, '-c:v', 'libx264', '-preset', 'veryfast',
                    '-b:v', '4500k', '-maxrate', '5000k', '-bufsize', '9000k', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
                    '-b:a', '128k', '-movflags', '+faststart', out], check=True)
    return out


def enviar_rascunho(arquivo, tok):
    size = os.path.getsize(arquivo)
    chunk = size if size <= 64e6 else 10 * 1024 * 1024
    total = 1 if chunk == size else size // chunk
    h = {'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json; charset=UTF-8'}
    r = requests.post(f'{TT}/post/publish/inbox/video/init/', headers=h, timeout=60, json={'source_info': {
        'source': 'FILE_UPLOAD', 'video_size': size, 'chunk_size': chunk, 'total_chunk_count': total}}).json()
    if r.get('error', {}).get('code') != 'ok': raise RuntimeError(f'init: {r}')
    pid, up = r['data']['publish_id'], r['data']['upload_url']
    with open(arquivo, 'rb') as f:
        for i in range(total):
            ini = i * chunk
            fim = size - 1 if i == total - 1 else ini + chunk - 1
            f.seek(ini); dados = f.read(fim - ini + 1)
            pr = requests.put(up, data=dados, timeout=600, headers={
                'Content-Type': 'video/mp4', 'Content-Length': str(len(dados)),
                'Content-Range': f'bytes {ini}-{fim}/{size}'})
            if pr.status_code not in (200, 201, 206): raise RuntimeError(f'upload parte {i}: {pr.status_code} {pr.text[:300]}')
    for _ in range(30):  # espera chegar na caixa de entrada do app
        st = requests.post(f'{TT}/post/publish/status/fetch/', headers=h, json={'publish_id': pid}, timeout=60).json()
        s = st.get('data', {}).get('status')
        if s in ('SEND_TO_USER_INBOX', 'PUBLISH_COMPLETE'): return pid, s
        if s == 'FAILED': raise RuntimeError(f'TikTok recusou o video: {st}')
        time.sleep(10)
    return pid, s


def candidatos():
    """Posts de video do FEED do riibeiro (nunca Reel de teste), do mais novo para o mais antigo.
    So entram posts publicados a partir de INICIO (config); com ENVIAR_ANTIGOS=true entram tambem os antigos."""
    inicio = CFG.get('INICIO', '2026-12-19T00:00:00+0000')
    antigos = CFG.get('ENVIAR_ANTIGOS') is True
    url, p = f'{G}/{RIB}/media', {'fields': 'id,timestamp,media_type,is_shared_to_feed', 'limit': 50,
                                  'access_token': META}
    novos, velhos = [], []
    while url:
        r = requests.get(url, params=p, timeout=60).json(); p = None
        for m in r.get('data', []):
            if m.get('media_type') != 'VIDEO' or m.get('is_shared_to_feed') is not True: continue
            (novos if m['timestamp'] >= inicio else velhos).append(m)
        if not antigos and r.get('data') and r['data'][-1]['timestamp'] < inicio: break
        url = r.get('paging', {}).get('next')
    return list(reversed(novos)) + (velhos if antigos else [])  # novos: mais antigo primeiro; depois o acervo


def rodar():
    tok = token_tiktok(grant_type='refresh_token', refresh_token=CFG['REFRESH_TOKEN'])
    for m in candidatos():
        if doc(f'shingitai_tiktok/{m["id"]}').get('status') in ('enviado', 'sem_video', 'erro'): continue
        src = g(m['id'], fields='id,caption,media_url,permalink')
        try:
            arq = baixar(src)
        except subprocess.CalledProcessError as e:
            gravar(f'shingitai_tiktok/{m["id"]}', status='sem_video', obs=str(e)[:400]); continue
        try:
            pid, s = enviar_rascunho(arq, tok)
        except Exception as e:
            gravar(f'shingitai_tiktok/{m["id"]}', status='erro', obs=str(e)[:500], permalink=src.get('permalink', ''))
            raise
        gravar(f'shingitai_tiktok/{m["id"]}', status='enviado', publish_id=pid, tiktok_status=s or '',
               permalink=src.get('permalink', ''), legenda=src.get('caption') or '',
               enviado_em=datetime.datetime.now(datetime.timezone.utc).isoformat())
        print('RASCUNHO ENVIADO', src.get('permalink'), pid, s)
        return
    print('nenhum video novo do feed para mandar ao TikTok')


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'autorizar':
        token_tiktok(grant_type='authorization_code', code=sys.argv[2].strip(), redirect_uri=REDIRECT)
        print('TikTok autorizado e tokens salvos no Firestore')
    else:
        rodar()
