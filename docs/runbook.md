# Эксплуатация и диагностика локального стенда

## Docker Compose

```powershell
docker compose ps
docker compose logs --tail=100
docker compose restart backend
docker compose down
```

## Docker Swarm

```bash
docker node ls
docker stack services corporate-library
docker stack ps corporate-library
docker service logs --tail=100 corporate-library_backend
```

## Kubernetes

```powershell
kubectl -n corporate-library get pods,svc,pvc
kubectl -n corporate-library describe pod POD_NAME
kubectl -n corporate-library logs deployment/backend
kubectl -n corporate-library get events --sort-by=.lastTimestamp
```

## API и диагностика

- `http://localhost:8088/api/health` проверяет доступность API и PostgreSQL.
- HTTP 401 обычно означает отсутствующий/просроченный JWT или несовпадение issuer/audience.
- HTTP 403 означает отсутствие роли или прав на конкретный документ.
- HTTP 503 при запросе к API может указывать на недоступность Keycloak/JWKS или MinIO.
- Если загрузка не проходит, проверьте размер файла, MIME type и доступность MinIO.

## Резервное копирование

Порядок резервного копирования и восстановления PostgreSQL, MinIO и Keycloak описан в `docs/backup.md`. Резервная копия считается проверенной только после тестового восстановления.
