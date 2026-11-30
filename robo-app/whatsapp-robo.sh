#!/bin/bash
# Robô do WhatsApp (whatsapp-atendimento): ver o código (sai só criptografado) ou aplicar o patch e republicar.
set -e
S=whatsapp-atendimento; R=europe-west1; REG=us-central1-docker.pkg.dev/$GCP_PROJECT/app
ACAO=$(tr -d '[:space:]' < robo-app/whatsapp-acao.txt)
D=/tmp/$S; rm -rf $D; mkdir -p $D/src
ZIP=$(gcloud storage ls -l "gs://run-sources-$GCP_PROJECT-$R/services/$S/" | grep '\.zip' | sort -k2 | tail -1 | awk '{print $3}')
echo "fonte: $ZIP"; gcloud storage cp "$ZIP" $D/fonte.zip -q; (cd $D && unzip -q fonte.zip -d src)
echo "imagem atual: $(gcloud run services describe $S --region $R --format='value(spec.template.spec.containers[0].image)')"
if [ "$ACAO" = "ver" ]; then
  mkdir -p saida; K=$(openssl rand -hex 32)
  (cd $D/src && tar czf - --exclude=node_modules .) | openssl enc -aes-256-cbc -pbkdf2 -pass pass:$K -out saida/fonte.tgz.enc
  echo -n $K | openssl pkeyutl -encrypt -pubin -inkey robo-app/sessao-publica.pem -out saida/chave.enc
  exit 0
fi
python3 robo-app/whatsapp-app.py $D/src/index.js
node --check $D/src/index.js
ALVO=whatsappWebhook
cat > $D/src/Dockerfile <<DF
FROM node:22-slim
WORKDIR /app
COPY package*.json ./
RUN npm install --omit=dev --no-audit --no-fund
COPY . .
CMD ["npx","functions-framework","--target=$ALVO","--signature-type=http"]
DF
gcloud auth configure-docker us-central1-docker.pkg.dev -q >/dev/null
TAG=app-$GITHUB_SHA
docker build -q -t $REG/$S:$TAG $D/src >/dev/null && docker push -q $REG/$S:$TAG >/dev/null
ANT=$(gcloud run services describe $S --region $R --format='value(status.latestReadyRevisionName)')
gcloud run deploy $S --image $REG/$S:$TAG --region $R --clear-base-image -q 2>&1 | tail -2
echo "::notice::revisao anterior (para voltar): $ANT"
(cd $D/src && rm Dockerfile && zip -q -r ../novo.zip .) && gcloud storage cp $D/novo.zip "gs://run-sources-$GCP_PROJECT-$R/services/$S/app-$(date +%s).zip" -q
U=$(gcloud run services describe $S --region $R --format='value(status.url)'); echo "::notice::GET / -> $(curl -s -o /dev/null -w '%{http_code}' $U/)"
echo "::notice::ofertas: $(curl -s https://app-cursos-348938527666.us-central1.run.app/api/ofertas | head -c 900)"
for o in iniciantes forca nutricao; do echo "::notice::comprar/$o -> $(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' https://app-cursos-348938527666.us-central1.run.app/comprar/$o | cut -c1-60)"; done
echo "::notice::ROBO WHATSAPP ATUALIZADO"
