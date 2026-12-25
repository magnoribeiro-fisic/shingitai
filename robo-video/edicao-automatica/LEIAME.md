# Edição automática 3x por semana (Reels de TESTE no @magno.riibeiro)

- `render_modelo_reel46.py`: modelo de render do Reel 46 (narração Fenrir por linha + fundo com clipes + gráficos só com texto/borda + legenda em blocos + CTA faltando 4 s/2 s com gravação do app). Trabalha em /home/claude/r46 — copie, troque linhas.json, pool de clipes e a função overlay().
  Texto com auto-ajuste de largura (máx. 790 px = margem lateral ≥ 13%).
  Música CC0: freepd.com/Beat One.mp3 do repositório SoundSafari/CC0-1.0-Music (volume 0.11).
- `publicar_teste.py <video_url> <legenda.txt>`: publica SÓ como Reel de teste (trial_params MANUAL) no @magno.riibeiro e confere is_shared_to_feed=false. Credenciais em ~/.sec/cred.env (baixar pelo conector do Drive, apagar no fim).
- Hospedagem do vídeo: branch `video-publicar-reelNN` com o .mp4 → https://raw.githubusercontent.com/magnoribeiro-fisic/shingitai/<sha>/reelNN.mp4 (limpeza automática em 30 dias).
- `render_reel56_pov_tipos_da_barra.py` (21/12): molde POV "desfile de tipos" (@victorpareto Dg5tv-7yWgL) — cenas 3D estilo animação (gerar-imagem.yml, 9:16) com zoom lento, tarja "pov:" no topo, tag numerada por tipo, cartões de estudo sobre fundo desfocado, rostos dos tipos em círculo assistindo o final. Cenas em `bonecos-reel56/` (reaproveitáveis).
- `render_reel57_metade_da_barra.py` (25/12, sexta, COMENTÁRIOS): molde DhJFKZzBAGO (@protocolotreino3d) — gancho diagnóstico "metade", 1 palavra grande no topo por fase (1 · EMBAIXO / 2 · NO MEIO / 3 · EM CIMA), barras de amplitude, gráfico de estudo, boneco do app (barra pronada militar a/b sem fundo, em `bonecos-reel57/`), pergunta com botões + caixa de comentário, CTA com o recorte "Força 80 circuitos". Música CC0 freepd "Beat Thee".
