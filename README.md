# Корпоративная библиотека

Учебная контейнерная платформа управления корпоративными документами и разграничения доступа. Проект предназначен для локального развёртывания на Windows 10/11 через Docker Desktop и WSL 2; аренда VPS не требуется.

## Состав платформы

Шесть взаимодействующих сервисов: gateway (Nginx), frontend (Nginx), backend (FastAPI), PostgreSQL, MinIO и Keycloak. Docker Compose создаёт отдельные сети `edge`, `app` и `data`, а также постоянные тома БД, объектного хранилища и Keycloak.

## Функциональность

- OIDC-аутентификация через Keycloak и проверка JWT на API.
- Роли `reader`, `librarian`, `admin`.
- Загрузка, поиск, просмотр и скачивание документов.
- Приватная и общая видимость с серверной проверкой доступа.
- Метаданные и аудит в PostgreSQL, файлы в MinIO.
- Локальная панель администратора MinIO.

## Запуск

```powershell
Copy-Item .env.example .env
py scripts/generate_secrets.py
docker compose config -q
docker compose up -d --build
docker compose ps
```

Интерфейс: `http://localhost:8088/`. Подробный регламент запуска, проверки и остановки приведён в [`docs/local-run.md`](docs/local-run.md).

## Демонстрационные учётные записи

| Роль | Логин | Пароль |
|---|---|---|
| Reader | `reader.demo` | `ReaderDemo2026!` |
| Reader 2 | `reader2.demo` | `ReaderTwoDemo2026!` |
| Librarian | `librarian.demo` | `LibrarianDemo2026!` |
| Admin | `admin.demo` | `AdminDemo2026!` |

Учётные записи предназначены только для локального учебного стенда.

## Кластерная архитектура

- Docker Swarm: [`deploy/swarm/stack.yml`](deploy/swarm/stack.yml), порядок локального создания manager/worker-узлов — [`docs/deploy-swarm.md`](docs/deploy-swarm.md).
- Kubernetes: [`deploy/kubernetes/`](deploy/kubernetes/), локальный кластер Kind — [`docs/deploy-kubernetes.md`](docs/deploy-kubernetes.md).

Compose является основным исполняемым стендом. Swarm и Kubernetes — отдельные варианты оркестрации с собственными требованиями к образам, узлам и постоянному хранилищу.

## CI/CD

GitHub Actions выполняет unit-тесты, проверку синтаксиса Python, валидацию Compose и сборку контейнерных образов. Workflow публикации отправляет версии образов в GHCR при выпуске версии проекта. Локальный запуск приложения выполняется Docker Compose.

## Структура

```text
corporate-library/
├── .github/workflows/       # CI и публикация образов
├── backend/                 # FastAPI, JWT, RBAC, работа с файлами
├── db/                      # SQL-схема PostgreSQL
├── deploy/kubernetes/       # Kubernetes-манифесты и Kustomize
├── deploy/swarm/            # Docker Swarm stack
├── docs/                    # Архитектура, отчёт и эксплуатация
│   ├── report/              # Итоговый отчёт DOCX/PDF
│   └── presentation/        # Презентация PPTX/PDF
├── frontend/                # Веб-интерфейс
├── keycloak/                # Realm, клиенты, роли и demo users
├── scripts/                 # генерация секретов
├── tests/                   # unit-тесты правил доступа
├── docker-compose.yml
├── Dockerfile.gateway
└── Dockerfile.frontend
```
