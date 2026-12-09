import sys, re
p = sys.argv[1] + '/index.js'; s = open(p, encoding='utf-8').read()
novo_direct = """const PRESENTE = 'https://magnoribeiro-fisic.github.io/shingitai/presente/';
const DIRECT = [
  'Fala! Como prometido, aqui está seu presente 🎁 Meu protocolo de prancha: ' + PRESENTE + '\\n\\nE aqui o link do meu aplicativo personalizado, com a metodologia completa: {link}',
  'Opa, valeu pelo comentário! Seu presente tá aqui 🎁 Protocolo de prancha: ' + PRESENTE + '\\n\\nQuer a metodologia completa? Esse é o link do meu aplicativo: {link}',
  'Fala, guerreiro! Prometido é devido 🎁 Protocolo de prancha: ' + PRESENTE + '\\n\\nE o link do meu aplicativo personalizado tá aqui: {link}',
];"""
s2 = re.sub(r"const DIRECT = \[.*?\];", lambda m: novo_direct, s, count=1, flags=re.S)
assert s2 != s, 'DIRECT nao encontrado'
s3 = re.sub(r"const PUBLICA_LINK = \[.*?\];", """const PUBLICA_LINK = [
  'Te mandei o protocolo de prancha no direct! 🎁 Confere a caixa de mensagens 📩',
  'Enviado no seu direct! 🎁 Se não aparecer, confere as solicitações de mensagem 💪',
  'Já te mandei o presente no direct! 🔥 Qualquer coisa o link também tá na bio',
  'Mandei pra você no direct, dá uma conferida! 👊',
];""", s2, count=1, flags=re.S)
assert s3 != s2, 'PUBLICA_LINK nao encontrado'
open(p, 'w', encoding='utf-8').write(s3); print('patch ok')
