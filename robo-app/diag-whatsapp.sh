#!/bin/bash
# Sobe as mídias das boas-vindas para a Meta (confere se ela aceita) e grava os IDs para o robô.
pip install -q requests google-auth && python3 robo-app/whatsapp-midias.py
