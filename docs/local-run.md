# Локальное развёртывание корпоративной библиотеки

## Требования

- Windows 10/11 x64 с включённым WSL 2; Docker Desktop с backend WSL 2.
- Git for Windows и Python 3.10+ (для тестов и генерации секретов).
- Не менее 8 ГБ оперативной памяти рекомендуется; 4 ГБ свободного места на диске для образов и тестовых данных.
- В Docker Desktop состояние Engine — Running.

## Подготовка

В PowerShell из каталога проекта выполните:

```powershell
Copy-Item .env.example .env
py scripts/generate_secrets.py
```

Сгенерируйте четыре независимых значения и замените соответствующие значения в `.env`: `POSTGRES_PASSWORD`, `MINIO_ROOT_PASSWORD`, `KEYCLOAK_ADMIN_PASSWORD`. Для учебной демонстрации допускаются значения тестовых пользователей, перечисленные ниже; пароли сервисов должны оставаться уникальными.

## Проверка и запуск

```powershell
docker version
docker compose version
docker compose config -q
docker compose up -d --build
docker compose ps
```

При первом запуске Docker загрузит образы, соберёт gateway, frontend и backend, создаст bridge-сети и постоянные тома. Готовность PostgreSQL проверяется healthcheck. Keycloak и MinIO могут запускаться дольше API; если API временно сообщает о недоступности поставщика идентификации, проверьте логи и перезапустите backend после готовности Keycloak.

Откройте:

- `http://localhost:8088/` — веб-интерфейс;
- `http://localhost:8088/api/health` — проверка API и PostgreSQL;
- `http://localhost:8088/auth/` — Keycloak;
- `http://localhost:9001/` — консоль MinIO (только на локальном компьютере).

## Демонстрационные пользователи

| Роль | Логин | Пароль |
|---|---|---|
| Reader | `reader.demo` | `ReaderDemo2026!` |
| Reader 2 | `reader2.demo` | `ReaderTwoDemo2026!` |
| Librarian | `librarian.demo` | `LibrarianDemo2026!` |
| Admin | `admin.demo` | `AdminDemo2026!` |

Эти учётные записи предназначены для локального учебного стенда. Не публикуйте стенд в Интернет с указанными паролями.

## Проверка сценариев

1. Войдите как `reader.demo`, загрузите PDF как личный документ.
2. Выйдите и войдите как `reader2.demo`: приватный документ первого читателя не должен появиться в каталоге.
3. Войдите как `librarian.demo`, опубликуйте тестовый документ в общем доступе и проверьте, что оба читателя видят его.
4. Войдите как `admin.demo`, откройте журнал аудита и проверьте события загрузки, скачивания и изменения видимости.
5. Проверьте логи и состояние контейнеров:

```powershell
docker compose ps
docker compose logs --tail=100 gateway frontend backend keycloak postgres minio
docker compose logs -f backend
```

## Остановка и удаление данных

```powershell
docker compose down
```

Команда останавливает и удаляет контейнеры, но сохраняет именованные тома. Полный сброс тестовой среды:

```powershell
docker compose down -v
```

Вторая команда безвозвратно удаляет данные PostgreSQL, MinIO и Keycloak. Выполняйте её только при намеренном сбросе учебного стенда.

## Локальный сервер и доступ в сети

Сервис gateway привязан к `127.0.0.1:8088`, поэтому доступен только на этом компьютере. Для показа с другого устройства в одной доверенной локальной сети замените публикацию порта в `docker-compose.yml` на `8088:80`, разрешите TCP/8088 в брандмауэре Windows только для частной сети и используйте IPv4-адрес компьютера. Keycloak realm и issuer также должны быть изменены на тот же адрес; после изменения realm удалите том `keycloak_data` и запустите стек заново. Не открывайте учебный стенд в публичный Интернет.
