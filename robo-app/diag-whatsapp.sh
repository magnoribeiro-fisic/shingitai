#!/bin/bash
# Diagnóstico do robô do WhatsApp: lê os logs do Cloud Run (sem segredos; números mascarados).
S=whatsapp-atendimento
mask() { sed -E 's/[0-9]{8,}/<num>/g; s/(EAA|key=|Bearer )[A-Za-z0-9_\-]+/\1<x>/g' | cut -c1-600; }
echo "== revisões"; gcloud run revisions list --service $S --region europe-west1 --limit 5 --format='value(name,creationTimestamp)'
echo "== logs com video/media/erro (20 dias)"
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=$S AND (textPayload:(\"video\" OR \"vídeo\" OR \"media\" OR \"erro\" OR \"error\" OR \"failed\" OR \"131\") OR severity>=WARNING)" \
  --freshness=20d --limit=150 --format='value(timestamp,severity,textPayload,jsonPayload.message)' 2>&1 | mask
echo "== amostra geral (últimos 60)"
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=$S AND (textPayload!=\"\" OR jsonPayload.message!=\"\")" \
  --freshness=20d --limit=60 --format='value(timestamp,severity,textPayload,jsonPayload.message)' 2>&1 | mask
