#!/bin/bash
# Baixa o código atual dos robôs e mostra SÓ as linhas que chamam o Gemini (sem prompts nem segredos).
B=gs://run-sources-project-ca1348c0-fd1f-46bf-b8c-europe-west1/services
mkdir -p /tmp/r && cd /tmp/r
gcloud storage cp $B/whatsapp-atendimento/1795026457.499000.zip w.zip -q && unzip -q -o w.zip -d w
gcloud storage cp $B/instagram-comentarios/1795702926.500000.zip i.zip -q && unzip -q -o i.zip -d i
for d in w i; do echo "=== $d"; ls $d; cat $d/package.json; grep -n -E "generativelanguage|GEMINI|gemini-|fetch\(|inline_data|inlineData|file_data|upload" $d/*.js | cut -c1-220; done
