# Резервное копирование локального стенда

Резервирование охватывает PostgreSQL, MinIO и постоянные данные Keycloak. Согласованная копия должна включать метаданные, бинарные объекты, realm и конфигурацию. Именованные Docker-тома не являются резервными копиями.

1. Остановить загрузку и изменение документов на время окна обслуживания.
2. Сохранить дамп PostgreSQL:

```powershell
New-Item -ItemType Directory -Force .\backups | Out-Null
docker compose exec -T postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > .\backups\corporate-library.dump
```

3. Остановить backend, MinIO и Keycloak на время копирования данных:

```powershell
docker compose stop backend minio keycloak
```

4. Сохранить тома `minio_data` и `keycloak_data` на отдельный диск либо экспортировать данные средствами хранилищ. Для резервного копирования Docker-томов применяйте временный контейнер с подключением тома только для чтения.
5. Сохранить `keycloak/realm-export.json` и `.env` в защищённом месте. Файл `.env` содержит секреты и не должен попадать в Git.
6. Запустить сервисы и проверить вход, каталог, скачивание и аудит:

```powershell
docker compose start minio keycloak backend
docker compose ps
```

`pg_dump` создаёт согласованный снимок PostgreSQL, но не координирует его автоматически с MinIO. Поэтому на время копирования необходимо исключить изменения документов и зафиксировать время снимка. Каждую копию следует периодически восстанавливать в изолированной среде и сверять `object_key` с восстановленными объектами.
