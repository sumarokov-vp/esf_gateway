---
name: deploy
description: Деплой esf_gateway. Dev (localhost) или prod (smartist_bpm — тот же сервер, что и smartist_bot). Делегируется агенту devops.
allowed-tools: Bash(.claude/skills/deploy/scripts/*)
---

Делегируй задачу агенту **devops**.

Сервер тот же, что у `smartist_bot` и `smartist_bpm`. `esf_gateway` живёт рядом,
в `/opt/esf_gateway`, и поднимает свой стек: gateway (gRPC) + NCANode (подпись
ГОСТ-2015). `smartist_bot` ходит в gateway по gRPC.

**Доступ — per-machine.** Ни хост/пользователь/ключ, ни путь к секретам ЭЦП в
скриптах не захардкожены: они берутся из `.claude/config.local.yaml`
(`skills.deploy.prod_ssh_alias` и `skills.deploy.dsign_pass_entry`; резолвер —
`.claude/lib/machine_config.py`). Host/user/приватный ключ настроены под алиасом
в `~/.ssh/config`, ключ ЭЦП — только в `pass`.

Нет своего конфига — `cp .claude/config.local.yaml.example .claude/config.local.yaml`.

## Dev-деплой (по умолчанию)

Сервер: localhost. Compose: `docker/compose.yaml`.

```bash
.claude/skills/deploy/scripts/deploy_dev.sh
```

## Production-деплой

Сервер: по алиасу из `skills.deploy.prod_ssh_alias`. Compose: `docker/compose.prod.yaml`.

Шаги:
1. Чтение секретов ЭЦП из `pass` по пути из `skills.deploy.dsign_pass_entry`
2. `rsync` кода на сервер (`/opt/esf_gateway`)
3. Генерация `.env` на сервере из `pass` (ключ ЭЦП → `ESF_GATEWAY_NCANODE_KEY_*`)
4. `docker compose build` + `up -d` (gateway + NCANode)
5. Проверка статуса и логов

```bash
.claude/skills/deploy/scripts/deploy_prod.sh
```

> Подготовка/ротация ключа ЭЦП (истекает 12.11.2026): см.
> `.claude/skills/deploy/dsign-key-rotation.md` (локально, не в git). Без записи
> в `pass` prod-деплой упадёт на шаге 1.

## Аргументы

- `dev` (или без аргументов) → dev-деплой
- `prod` → production-деплой

> Зависит от `todos/014-docker.yaml` (Dockerfile + compose-файлы). До его
> выполнения `docker/compose*.yaml` ещё не существуют.

$ARGUMENTS
