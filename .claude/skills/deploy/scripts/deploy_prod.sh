#!/usr/bin/env bash
set -euo pipefail

# Per-machine доступ: SSH-алиас берётся из .claude/config.local.yaml
# (gitignored, у каждого разработчика свой); host/user/ключ — в ~/.ssh/config
# под этим алиасом. Резолвер — .claude/lib/machine_config.py.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
REMOTE_HOST="${PROD_SSH_ALIAS:-$(uv run --quiet "$REPO_ROOT/.claude/lib/machine_config.py" deploy prod_ssh_alias)}"
REMOTE_DIR="/opt/esf_gateway"
# Локальный корень репо — выводится из расположения скрипта, а не захардкожен
# под конкретную машину (раньше здесь был абсолютный путь одного разработчика).
LOCAL_DIR="$REPO_ROOT"

# Запись pass с ключом ЭЦП ТОО (ГОСТ-2022): 1-я строка — пароль к .p12,
# поле `b64:` — base64 от .p12, `tin:` — БИН отправителя. Опционально `signer:`.
# x509Certificate НЕ хранится в pass — выводится из .p12 ниже (единый источник).
# Путь к записи — в .claude/config.local.yaml (skills.deploy.dsign_pass_entry),
# а не захардкожен здесь: у каждого разработчика может быть свой.
PASS_ENTRY="${DSIGN_PASS_ENTRY:-$(uv run --quiet "$REPO_ROOT/.claude/lib/machine_config.py" deploy dsign_pass_entry)}"

echo "=== Production deploy: esf_gateway ==="

echo "[1/5] Reading ЭЦП secrets from pass (${PASS_ENTRY})..."
# pass работает локально (GPG-agent пользователя). Секреты держим в переменных;
# в argv команд они не попадают (на сервер уходят через stdin ssh).
if ! PASS_BLOB="$(pass "$PASS_ENTRY" 2>/dev/null)"; then
    echo "ОШИБКА: запись pass '${PASS_ENTRY}' не найдена." >&2
    echo "  Путь берётся из .claude/config.local.yaml (skills.deploy.dsign_pass_entry)." >&2
    exit 1
fi
KEY_PASSWORD="$(printf '%s\n' "$PASS_BLOB" | sed -n '1p')"
KEY_B64="$(printf '%s\n' "$PASS_BLOB" | sed -n 's/^b64: //p')"
ESF_TIN="$(printf '%s\n' "$PASS_BLOB" | sed -n 's/^tin: //p')"
ESF_SIGNER="$(printf '%s\n' "$PASS_BLOB" | sed -n 's/^signer: //p')"
if [[ -z "$KEY_B64" || -z "$KEY_PASSWORD" ]]; then
    echo "ОШИБКА: в записи pass нет пароля (1-я строка) или поля 'b64:'." >&2
    exit 1
fi
# tin/x509/signer — учётка отправителя для createSession/uploadAwp.
[[ -z "$ESF_TIN" ]] && echo "  ВНИМАНИЕ: tin не задан в pass (ESF_GATEWAY_ESF_TIN пуст)." >&2

# x509Certificate выводим из того же .p12 (единый источник истины — pass).
# createSession ждёт base64 DER сертификата одной строкой (без PEM-заголовков).
# openssl -legacy нужен для чтения PBE-обёртки .p12 (OpenSSL 3); делается локально.
ESF_X509="$(printf '%s' "$KEY_B64" | base64 -d 2>/dev/null \
    | openssl pkcs12 -clcerts -nokeys -passin "pass:${KEY_PASSWORD}" -legacy 2>/dev/null \
    | openssl x509 -outform DER 2>/dev/null | base64 -w0)"
if [[ -z "$ESF_X509" ]]; then
    echo "ОШИБКА: не удалось извлечь x509 из .p12 (openssl/-legacy?). createSession упадёт." >&2
    exit 1
fi

echo "[2/5] Syncing files to ${REMOTE_HOST}:${REMOTE_DIR}..."
rsync -az --delete \
    --exclude='.venv/' \
    --exclude='.git/' \
    --exclude='__pycache__/' \
    --exclude='.env' \
    --exclude='*.pyc' \
    --exclude='.claude/' \
    --exclude='todos/' \
    --exclude='.mypy_cache/' \
    --exclude='.ruff_cache/' \
    --exclude='.pytest_cache/' \
    --exclude='.import_linter_cache/' \
    "$LOCAL_DIR/" "${REMOTE_HOST}:${REMOTE_DIR}/"

echo "[3/5] Generating ${REMOTE_DIR}/.env from pass on ${REMOTE_HOST}..."
# .env не коммитится и не rsync'ится — генерируется из pass при каждом деплое.
# Секреты передаём через stdin (heredoc), а не в argv: в `ps` на сервере их не видно.
# ESF_ENVIRONMENT/NCANODE_BASE_URL заданы в compose (environment:) — здесь не дублируем.
ssh "$REMOTE_HOST" "umask 077 && cat > ${REMOTE_DIR}/.env" <<EOF
# СГЕНЕРИРОВАНО deploy_prod.sh из pass (${PASS_ENTRY}). Не редактировать вручную.
ESF_GATEWAY_ESF_USE_FAKES=false
ESF_GATEWAY_NCANODE_KEY_B64=${KEY_B64}
ESF_GATEWAY_NCANODE_KEY_PASSWORD=${KEY_PASSWORD}
ESF_GATEWAY_ESF_TIN=${ESF_TIN}
ESF_GATEWAY_ESF_SENDER_SIGNER_NAME=${ESF_SIGNER}
ESF_GATEWAY_ESF_X509_CERTIFICATE=${ESF_X509}
EOF

echo "[4/5] Building & starting containers (gateway + NCANode)..."
ssh "$REMOTE_HOST" "cd ${REMOTE_DIR} && docker compose -f docker/compose.prod.yaml build && docker compose -f docker/compose.prod.yaml up -d"

echo "[5/5] Status and logs..."
ssh "$REMOTE_HOST" "cd ${REMOTE_DIR} && docker compose -f docker/compose.prod.yaml ps && echo '---' && docker compose -f docker/compose.prod.yaml logs --tail=30"

echo "=== Deploy complete ==="
