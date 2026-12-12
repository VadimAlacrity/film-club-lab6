# Голосование за фильм в киноклубе

Лабораторная работа № 6, тема 24. Участники предлагают фильмы, выбирают один фильм и видят общий рейтинг по количеству голосов. Названия фильмов и имена участников сравниваются без учёта регистра и крайних пробелов. Имя используется только для ограничения повторного голоса в учебном опросе.

## Сборка и запуск

Из корня проекта выполните:

```bash
docker build -t film-club:local .
docker run -d --name film-club -p 8000:8000 -v film-club-data:/data film-club:local
curl -fsS http://127.0.0.1:8000/health
```

Откройте [веб-страницу](http://127.0.0.1:8000/) или [Swagger UI с возможностью отправлять запросы](http://127.0.0.1:8000/docs). При запуске на Ubuntu в VirtualBox с сетевым мостом в браузере Windows укажите IP виртуальной машины и порт 8000. Узнать IP можно командой `hostname -I`.

Предложите два фильма. Введите имя, выберите фильм и проголосуйте. Результат обновится. Попробуйте проголосовать повторно с тем же именем и убедитесь, что приложение отклоняет повторный голос. Команда `docker rm -f film-club` удаляет контейнер, а именованный том сохраняет фильмы и голоса.

## Локальные тесты и OpenAPI

Требуется Python 3.12. В активированном виртуальном окружении выполните:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python export_openapi.py
```

Спецификация находится в `docs/openapi.json`. GitHub Actions заново генерирует её перед публикацией. На GitHub Pages Swagger UI показывает документацию. Отправка запросов доступна в Swagger UI запущенного сервера.

## Что запускается в GitHub Actions

- `tests.yml` проверяет Pull Request посредством pytest.
- `publish.yml` повторно проверяет тесты после пуша в `main`. После успеха один job публикует Swagger UI и OpenAPI в GitHub Pages, второй собирает и отправляет контейнер в GHCR с тегами `latest` и `sha-<хеш коммита>`. Ручной запуск также доступен из Actions.

## Публикация из своего аккаунта

1. Создайте пустой публичный репозиторий `film-club-lab6`. Загрузите содержимое корня проекта, включая скрытый каталог `.github`. При использовании Git выполните в этом каталоге:

   ```bash
   git init -b main
   git add .
   git commit -m "Добавить приложение киноклуба и CI/CD"
   git remote add origin https://github.com/ВАШ-ЛОГИН/film-club-lab6.git
   git push -u origin main
   ```

2. Откройте **Settings → Pages**, выберите **Source → GitHub Actions**. Если первый запуск уже завершился ошибкой на этапе Pages, запустите **Actions → Publish Pages and image → Run workflow** для `main`.
3. Когда появится пакет GHCR, откройте его **Package settings → Change visibility → Public**. Проверьте анонимное скачивание с пустой конфигурацией Docker в Bash на Ubuntu. В имени образа укажите логин и репозиторий строчными буквами:

   ```bash
   anonymous_config=$(mktemp -d)
   docker --config "$anonymous_config" pull ghcr.io/ваш-логин/film-club-lab6:latest
   ```

4. Откройте опубликованную страницу из **Settings → Pages** и поместите её URL в поле **Website** блока **About** на главной странице репозитория.
5. Создайте демонстрационную ветку с небольшим изменением README и откройте Pull Request в `main`. Проверьте, что workflow **Tests** завершился успешно. Пример команд для ветки после первой публикации:

   ```bash
   git switch -c demo-pr
   printf '\nПроверка CI при открытии Pull Request.\n' >> README.md
   git add README.md
   git commit -m "Проверить запуск CI для Pull Request"
   git push -u origin demo-pr
   ```

   Затем на GitHub нажмите **Compare & pull request** и **Create pull request**.


При проверке голосования можно использовать разные имена участников и сравнить порядок фильмов в рейтинге.
