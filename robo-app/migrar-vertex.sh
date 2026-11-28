#!/bin/bash
# Migra os robôs (WhatsApp e comentários) para o Gemini do Vertex AI e republica.
# O código vem do próprio Google Cloud (não fica no GitHub público); a versão alterada volta para o mesmo bucket.
set -e
R=europe-west1; REG=us-central1-docker.pkg.dev/$GCP_PROJECT/app
gcloud auth configure-docker us-central1-docker.pkg.dev -q >/dev/null
for par in "whatsapp-atendimento:whatsappWebhook" "instagram-comentarios:instagramWebhook"; do
  S=${par%%:*}; ALVO=${par##*:}; D=/tmp/$S; rm -rf $D; mkdir -p $D
  FONTE=$(gcloud run services describe $S --region $R --format=json | python3 -c 'import json,sys;print(json.load(sys.stdin)["metadata"]["annotations"]["run.googleapis.com/build-source-location"].split("#")[0])')
  echo "== $S  (fonte: $FONTE)"
  gcloud storage cp "$FONTE" $D/fonte.zip -q && (cd $D && unzip -q fonte.zip -d src)
  python3 robo-app/vertex.py $D/src
  node --check $D/src/index.js
  cat > $D/src/Dockerfile <<DF
FROM node:22-slim
WORKDIR /app
COPY package*.json ./
RUN npm install --omit=dev --no-audit --no-fund
COPY . .
CMD ["npx","functions-framework","--target=$ALVO","--signature-type=http"]
DF
  docker build -q -t $REG/$S:vertex-$GITHUB_SHA $D/src >/dev/null && docker push -q $REG/$S:vertex-$GITHUB_SHA >/dev/null
  ANT=$(gcloud run services describe $S --region $R --format='value(status.latestReadyRevisionName)')
  gcloud run deploy $S --image $REG/$S:vertex-$GITHUB_SHA --region $R --clear-base-image -q 2>&1 | tail -2
  echo "revisão anterior (para voltar se precisar): $ANT"
  (cd $D/src && rm Dockerfile && zip -q -r ../vertex.zip .) && gcloud storage cp $D/vertex.zip "gs://run-sources-$GCP_PROJECT-$R/services/$S/vertex-$(date +%s).zip" -q
  U=$(gcloud run services describe $S --region $R --format='value(status.url)'); echo "GET / -> $(curl -s -o /dev/null -w '%{http_code}' $U/)"
done
echo "MIGRACAO OK"
