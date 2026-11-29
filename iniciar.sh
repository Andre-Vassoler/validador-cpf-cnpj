#!/usr/bin/env sh
# Sobe o site do Validador de CPF e CNPJ em http://127.0.0.1:8000/
cd "$(dirname "$0")" || exit 1
exec python3 servidor.py "$@"
