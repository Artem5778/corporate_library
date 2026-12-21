# Публикация проекта в GitHub

1. Создайте пустой репозиторий на GitHub.
2. В корне проекта выполните:

```bash
git init
git add .
git status
git commit -m "Initial corporate library platform"
git branch -M main
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

3. Проверьте, что `.env`, заполненные Kubernetes Secret, резервные копии, ключи и пароли не попали в коммит.
4. Во вкладке Actions дождитесь завершения CI. Workflow выполняет unit-тесты, статические проверки, валидацию Compose и сборку трёх образов.
5. Workflow `publish.yml` публикует backend, frontend и gateway в GitHub Container Registry при push в `main` или создании тега `v*`.

Образы предназначены для локальных кластерных экспериментов Swarm и Kubernetes. Основной Compose-стенд собирает образы непосредственно на локальном компьютере.
