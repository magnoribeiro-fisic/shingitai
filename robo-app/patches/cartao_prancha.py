import sys, re
p = sys.argv[1] + '/index.js'; s = open(p, encoding='utf-8').read()
s = re.sub(r"const PRESENTE = .*?\n", '', s); s = re.sub(r"const NIVEL = .*?\n", '', s)
novo_direct = """const PRESENTE = 'https://magnoribeiro-fisic.github.io/shingitai/presente/';
const NIVEL = '\\n\\nEsse exercício vem do Força de Lutador, meu método pra quem já faz 10 barras e 20 flexões ou mais. Se você ainda faz menos de 10 barras ou menos de 20 flexões, o seu ponto de partida é o Físico de Lutador: Iniciantes.';
const DIRECT = [
  'Fala! Como prometido, aqui está seu presente 🎁 Meu protocolo de prancha: ' + PRESENTE + NIVEL + '\\n\\nOs dois métodos estão no meu aplicativo personalizado: {link}',
  'Opa, valeu pelo comentário! Seu presente tá aqui 🎁 Protocolo de prancha: ' + PRESENTE + NIVEL + '\\n\\nLink do meu aplicativo, com os dois métodos: {link}',
  'Fala, guerreiro! Prometido é devido 🎁 Protocolo de prancha: ' + PRESENTE + NIVEL + '\\n\\nOs dois estão no meu aplicativo personalizado: {link}',
];"""
s2 = re.sub(r"const DIRECT = \[.*?\];", lambda m: novo_direct, s, count=1, flags=re.S)
assert 'const NIVEL' in s2, 'DIRECT nao encontrado'
s3 = re.sub(r"const PUBLICA_LINK = \[.*?\];", """const PUBLICA_LINK = [
  'Te mandei o protocolo de prancha no direct! 🎁 Confere a caixa de mensagens 📩',
  'Enviado no seu direct! 🎁 Se não aparecer, confere as solicitações de mensagem 💪',
  'Já te mandei o presente no direct! 🔥 Qualquer coisa o link também tá na bio',
  'Mandei pra você no direct, dá uma conferida! 👊',
];""", s2, count=1, flags=re.S)
assert 'const PUBLICA_LINK' in s3, 'PUBLICA_LINK nao encontrado'
open(p, 'w', encoding='utf-8').write(s3); print('patch ok')
