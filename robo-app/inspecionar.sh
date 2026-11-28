#!/bin/bash
# Mostra como os robôs do Google Cloud estão publicados (sem segredos).
for s in "whatsapp-atendimento europe-west1" "instagram-comentarios europe-west1"; do
  set -- $s
  echo "=== $1"
  gcloud run services describe $1 --region $2 --format=json | python3 -c '
import json,sys; d=json.load(sys.stdin); t=d["spec"]["template"]; c=t["spec"]["containers"][0]; a=d["metadata"].get("annotations",{})
print("sa:", t["spec"].get("serviceAccountName")); print("imagem:", c.get("image"))
print("env:", [e["name"] for e in c.get("env",[])]); print("anot:", {k:v for k,v in a.items() if "source" in k or "build" in k or "function" in k or "base" in k})
print("tmpl anot:", {k:v for k,v in t["metadata"].get("annotations",{}).items() if "source" in k or "function" in k or "base" in k})'
done
echo "=== buckets"; gcloud storage buckets list --format="value(name)"
for b in $(gcloud storage buckets list --format="value(name)" | grep -E "run-sources|gcf"); do gcloud storage ls -l -r gs://$b | tail -8; done
