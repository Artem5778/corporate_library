# Локальная кластерная демонстрация Docker Swarm

## Назначение

Docker Swarm демонстрирует кластеризацию контейнерных сервисов, overlay-сети, распределение задач, желаемое число реплик и rolling update. Для настоящего мног узлового кластера используются несколько локальных Linux-узлов (виртуальные машины Hyper-V/VirtualBox либо отдельные компьютеры) в одной частной сети. Один Docker Desktop Engine позволяет включить режим Swarm, но сам по себе не создаёт несколько независимых узлов.

## Схема стенда

- `swarm-manager` — управляющий узел, хранит состояние кластера.
- `swarm-worker-1` и `swarm-worker-2` — рабочие узлы для запуска реплик.
- Все узлы доступны друг другу по частной сети; между ними разрешены TCP 2377, TCP/UDP 7946 и UDP 4789.
- Узел с постоянными томами помечается меткой `storage=true`.

## Инициализация

На manager:

```bash
docker swarm init --advertise-addr <MANAGER_PRIVATE_IP>
docker node ls
docker swarm join-token worker
```

На каждом worker выполните команду `docker swarm join`, которую выдал manager. Затем на manager:

```bash
docker node ls
docker node update --label-add storage=true <NODE_WITH_STORAGE>
```

## Сборка и публикация образов

Из корня репозитория соберите gateway, frontend и backend и опубликуйте их в доступном registry. Пример для GitHub Container Registry приведён в `docs/github-publish.md`. Перед stack deploy задайте в окружении переменные `BACKEND_IMAGE`, `FRONTEND_IMAGE`, `GATEWAY_IMAGE`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`, `KEYCLOAK_ADMIN_PASSWORD` и `OIDC_AUDIENCE`. Образы должны быть опубликованы в registry и доступны всем узлам. Для демонстрации с браузера на хостовом компьютере используйте SSH-туннель к опубликованному порту manager, чтобы внешний адрес оставался `http://localhost:8088` и совпадал с issuer и redirect URI Keycloak.

```bash
docker stack config -c deploy/swarm/stack.yml
docker stack deploy -c deploy/swarm/stack.yml corporate-library
docker stack services corporate-library
docker stack ps corporate-library
```

## Проверка и обновление

```bash
docker service ls
docker service ps corporate-library_backend
docker service update --image <NEW_BACKEND_IMAGE> corporate-library_backend
docker service logs -f corporate-library_backend
```

Сервисы данных закрепляются за узлом с меткой `storage=true`; локальные named volumes не реплицируются между узлами автоматически. Для сохранности данных в распределённом кластере требуется отдельное общее или реплицируемое хранилище и проверенная стратегия резервного копирования.

## Завершение

```bash
docker stack rm corporate-library
docker swarm leave --force
```

Команду `swarm leave --force` выполняют на узлах после удаления стека. Удаление стека не является резервным копированием и не гарантирует удаление томов.

Для доступа с хостового Windows-компьютера к manager VM откройте отдельное окно PowerShell и создайте SSH-туннель:

```powershell
ssh -L 8088:127.0.0.1:8088 <USER>@<MANAGER_IP>
```

Пока SSH-сеанс открыт, браузер на хосте обращается к `http://localhost:8088`. Это сохраняет согласованность локального OIDC issuer и redirect URI.
