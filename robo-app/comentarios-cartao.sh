#!/bin/bash
# Robô de comentários do Instagram: ver o código (MODO=ver, sai criptografado) ou aplicar um patch (MODO=aplicar, PATCH=arquivo .py) e republicar.
set -e
R=europe-west1; S=instagram-comentarios; ALVO=instagramWebhook; REG=us-central1-docker.pkg.dev/$GCP_PROJECT/app
D=/tmp/$S; rm -rf $D; mkdir -p $D
FONTE=$(gcloud run services describe $S --region $R --format=json | python3 -c 'import json,sys;a=json.load(sys.stdin)["metadata"]["annotations"];print(a.get("run.googleapis.com/build-source-location","").split("#")[0])')
if [ -z "$FONTE" ]; then FONTE=$(gcloud storage ls "gs://run-sources-$GCP_PROJECT-$R/services/$S/" | sort | tail -1); fi
ULT=$(gcloud storage ls "gs://run-sources-$GCP_PROJECT-$R/services/$S/" | grep -E 'cartao-' | sort | tail -1 || true)
[ -z "$ULT" ] && ULT=$(gcloud storage ls "gs://run-sources-$GCP_PROJECT-$R/services/$S/" | grep -E 'vertex-' | sort | tail -1 || true)
[ -n "$ULT" ] && FONTE=$ULT
echo "fonte: $FONTE"
gcloud storage cp "$FONTE" $D/fonte.zip -q && (cd $D && unzip -q fonte.zip -d src)
if [ "$MODO" = "ver" ]; then
  mkdir -p saida; (cd $D/src && tar czf /tmp/src.tgz --exclude=node_modules .)
  printf '%s' "$CHAVE_PUBLICA" > /tmp/pub.pem; head -c 32 /dev/urandom | xxd -p -c 64 > /tmp/k.txt
  openssl enc -aes-256-cbc -pbkdf2 -salt -in /tmp/src.tgz -out saida/codigo.enc -pass file:/tmp/k.txt
  openssl pkeyutl -encrypt -pubin -inkey /tmp/pub.pem -pkeyopt rsa_padding_mode:oaep -pkeyopt rsa_oaep_md:sha256 -in /tmp/k.txt -out saida/chave.enc
  exit 0
fi
python3 "$PATCH" $D/src
node --check $D/src/index.js
cat > $D/src/Dockerfile <<DF
FROM node:22-slim
WORKDIR /app
COPY package*.json ./
RUN npm install --omit=dev --no-audit --no-fund
COPY . .
CMD ["npx","functions-framework","--target=$ALVO","--signature-type=http"]
DF
gcloud auth configure-docker us-central1-docker.pkg.dev -q >/dev/null
docker build -q -t $REG/$S:cartao-$GITHUB_SHA $D/src >/dev/null && docker push -q $REG/$S:cartao-$GITHUB_SHA >/dev/null
ANT=$(gcloud run services describe $S --region $R --format='value(status.latestReadyRevisionName)')
gcloud run deploy $S --image $REG/$S:cartao-$GITHUB_SHA --region $R --clear-base-image -q 2>&1 | tail -2
echo "revisão anterior (para voltar se precisar): $ANT"
(cd $D/src && rm Dockerfile && zip -q -r ../novo.zip . -x 'node_modules/*') && gcloud storage cp $D/novo.zip "gs://run-sources-$GCP_PROJECT-$R/services/$S/cartao-$(date +%s).zip" -q
U=$(gcloud run services describe $S --region $R --format='value(status.url)'); echo "GET / -> $(curl -s -o /dev/null -w '%{http_code}' $U/)"
echo "CARTAO OK"
