#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-http://localhost:8000}"
AUTH_HEADER=()

pp() { python -m json.tool; }

echo "== register =="
curl -s -X POST "$BASE_URL/api/auth/register" -H 'Content-Type: application/json' \
  -d '{"codigo":"20232020999","nombres":"Juan Carlos","apellidos":"Quintero Rubiano","correo":"jcqui99@example.com","contrasena":"Hash@2024!","grupo_id":"G-AZUL"}' | pp

echo "== login =="
LOGIN=$(curl -s -X POST "$BASE_URL/api/auth/login" -H 'Content-Type: application/json' \
  -d '{"codigo":"20232020999","contrasena":"Hash@2024!"}')
echo "$LOGIN" | pp
TOKEN=$(echo "$LOGIN" | python -c 'import sys,json; print(json.load(sys.stdin)["data"]["access_token"])')

# verify-2fa requires TOTP code from DB; in smoke environment set manually if needed
echo "TOKEN=$TOKEN"
