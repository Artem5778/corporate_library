# Локальное развёртывание Kubernetes через Kind

## Требования

Docker Desktop с активным Engine, `kubectl`, Kind и 8 ГБ свободной оперативной памяти. Kind создаёт Kubernetes-кластер из Docker-контейнеров и подходит для локальной учебной демонстрации.

## Создание кластера

Из корня репозитория:

```powershell
kind create cluster --name corporate-library --config deploy/kubernetes/kind-config.yaml
kubectl cluster-info --context kind-corporate-library
kubectl get nodes
```

Конфигурация содержит один control-plane и два worker-узла. Это локальные контейнерные узлы, а не отдельные физические серверы.

## Подготовка образов

Соберите API и frontend/gateway образы из корня проекта и загрузите их в Kind:

```powershell
docker build -t corporate-library-api:local ./backend
docker build -t corporate-library-frontend:local -f Dockerfile.frontend .
docker build -t corporate-library-gateway:local -f Dockerfile.gateway .
kind load docker-image corporate-library-api:local --name corporate-library
kind load docker-image corporate-library-frontend:local --name corporate-library
kind load docker-image corporate-library-gateway:local --name corporate-library
```

## Секреты и применение манифестов

Создайте namespace и секреты из локальных значений. Файл с паролями не добавляйте в Git:

```powershell
kubectl create namespace corporate-library
kubectl -n corporate-library create secret generic library-secrets --from-literal=POSTGRES_DB=corporate_library --from-literal=POSTGRES_USER=library_app --from-literal=POSTGRES_PASSWORD=<DB_PASSWORD> --from-literal=DATABASE_URL=postgresql://library_app:<DB_PASSWORD>@postgres:5432/corporate_library --from-literal=S3_ACCESS_KEY=<MINIO_USER> --from-literal=S3_SECRET_KEY=<MINIO_PASSWORD> --from-literal=KEYCLOAK_ADMIN=kc-admin --from-literal=KEYCLOAK_ADMIN_PASSWORD=<KC_PASSWORD>
kubectl apply -f https://raw.githubusercontent.com/rancher/local-path-provisioner/v0.0.31/deploy/local-path-storage.yaml
kubectl apply -k deploy/kubernetes
```

Проверьте соответствие image names в манифестах локально собранным тегам. Для локального Kind используется `imagePullPolicy: IfNotPresent`. Gateway манифестом `nginx` обслуживает UI и проксирует API/Keycloak; образ `corporate-library-frontend:local` остаётся собранным артефактом для Swarm/Compose и не используется как отдельный Pod в данном Kubernetes-профиле.

## Проверка

```powershell
kubectl -n corporate-library get pods,svc,pvc
kubectl -n corporate-library get events --sort-by=.lastTimestamp
kubectl -n corporate-library logs deployment/backend
kubectl -n corporate-library port-forward service/nginx 8088:80
```

После запуска port-forward откройте `http://localhost:8088/`. Проверьте `/api/health`, вход через Keycloak и разграничение доступа. PVC должны перейти в Bound; для локального кластера Kind применяется стандартный provisioner, если он включён в конфигурации среды.

## Удаление стенда

```powershell
kubectl delete namespace corporate-library
kind delete cluster --name corporate-library
```

Удаление namespace уничтожает ресурсы и данные PVC. Сначала выполните резервное копирование, если данные нужны.
