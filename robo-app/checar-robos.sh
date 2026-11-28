#!/bin/bash
for S in whatsapp-atendimento instagram-comentarios; do
  U=https://$S-348938527666.europe-west1.run.app
  echo "== $S"
  echo "corpo GET /: $(curl -s $U/ | head -c 120)"
  echo "verificacao falsa: $(curl -s "$U/?hub.mode=subscribe&hub.verify_token=x&hub.challenge=1" -o /dev/null -w '%{http_code}')"
  gcloud run services describe $S --region europe-west1 --format='value(spec.template.metadata.annotations)' | tr ';' '\n' | grep -i invoker || true
  gcloud run services get-iam-policy $S --region europe-west1 --format=json | python3 -c 'import json,sys;print("iam:",json.load(sys.stdin).get("bindings"))'
  gcloud run services describe $S --region europe-west1 --format=json | python3 -c 'import json,sys;d=json.load(sys.stdin);print("invokerIamDisabled:",d["metadata"].get("annotations",{}).get("run.googleapis.com/invoker-iam-disabled"))'
done
