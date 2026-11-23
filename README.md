# LexiCards — Backend API

Веб-платформа для изучения иностранных слов с помощью тематических наборов карточек.  
В репозитории находится серверная часть на **FastAPI**, схема базы данных **PostgreSQL**, миграции **Alembic** и скрипт заполнения тестовыми данными.

## Стек технологий

- **Python 3.11+** и **FastAPI** — REST API и автоматическая документация OpenAPI / Swagger UI
- **PostgreSQL** — реляционная БД (справочник языков, пользователи, наборы, общий каталог слов, связи M:N, триггер проверки языковых пар, триграммный поиск `pg_trgm`)
- **SQLAlchemy 2.0 ORM** — модели и работа с БД
- **Alembic** — миграции схемы базы данных
- **Pydantic v2** — валидация запросов и сериализация ответов
- **PyJWT (HS256) + bcrypt** — JWT-аутентификация, хеширование паролей и отзыв токенов через таблицу `revoked_tokens` (blacklist)

## Структура проекта

```text
Lexicards/
├── alembic/                 # Конфигурация и файлы миграций БД
│   └── versions/
│       ├── 0001_initial_schema.py
│       └── 0002_add_revoked_tokens.py
├── app/
│   ├── routers/             # Эндпоинты REST API (auth, users, languages, decks, words)
│   ├── config.py            # Чтение переменных окружения из .env
│   ├── database.py          # Подключение SQLAlchemy к PostgreSQL
│   ├── deps.py              # Зависимости FastAPI (get_db, get_current_user)
│   ├── main.py              # Точка входа FastAPI, middleware и роутеры
│   ├── middleware.py        # JWTAuthMiddleware (проверка токена и blacklist)
│   ├── models.py            # ORM-модели таблиц
│   ├── schemas.py           # Pydantic-схемы
│   └── security.py          # bcrypt и генерация/проверка JWT
├── database/                # Исходные SQL-скрипты и дамп БД
│   ├── schema.sql
│   ├── seed.sql
│   └── dump.sql
├── alembic.ini              # Настройки Alembic
├── seed.py                  # ORM-скрипт заполнения БД тестовыми данными
├── requirements.txt         # Зависимости Python
├── .env.example             # Шаблон переменных окружения
└── .gitignore
```

## Требования

Перед началом работы убедитесь, что на компьютере установлены:

- **Git**
- **Python 3.11+**
- **PostgreSQL 15+** (локальный сервер, запуск выполняется без Docker)

## Быстрый старт (развёртывание с нуля)

### 1. Клонирование репозитория

```bash
git clone https://github.com/ilyaesaulov00/Lexicards.git
cd Lexicards
```

### 2. Создание виртуального окружения и установка зависимостей

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> Если PowerShell запрещает запуск скриптов активации, выполните один раз:  
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Создание базы данных в PostgreSQL

Создайте пустую базу данных `lexicards` с кодировкой `UTF8` любым удобным способом:

- **Через pgAdmin 4:** `Databases -> Create -> Database...` → имя `lexicards`, кодировка `UTF8`.
- **Через `psql`:**
  ```sql
  CREATE DATABASE lexicards ENCODING 'UTF8';
  ```

> **Важно про расширение `pg_trgm`:** первая миграция автоматически выполняет `CREATE EXTENSION IF NOT EXISTS pg_trgm;`. Если вы подключаетесь не под суперпользователем `postgres`, заранее включите расширение от имени суперпользователя в базе `lexicards`:
> ```sql
> CREATE EXTENSION IF NOT EXISTS pg_trgm;
> ```

### 4. Настройка переменных окружения (`.env`)

Скопируйте шаблон `.env.example` в файл `.env` в корне проекта:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**
```bash
cp .env.example .env
```

Сгенерируйте случайный ключ для подписи JWT:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Откройте `.env` и подставьте свои данные подключения к PostgreSQL и сгенерированный ключ:

```env
DATABASE_URL=postgresql+psycopg://postgres:ВАШ_ПАРОЛЬ@localhost:5432/lexicards
JWT_SECRET_KEY=ВСТАВЬТЕ_СГЕНЕРИРОВАННЫЙ_КЛЮЧ
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60
```

> Файл `.env` добавлен в `.gitignore` — не коммитьте его в репозиторий.

### 5. Применение миграций БД (Alembic)

На чистой базе `lexicards` выполните:

```bash
alembic upgrade head
```

Команда создаст все таблицы (`languages`, `users`, `decks`, `words`, `deck_words`, `revoked_tokens`), ограничения `CHECK`, индексы и триггер `trg_check_deck_word_languages`.

<details>
<summary>Если вы сначала вручную развернули таблицы из <code>database/schema.sql</code> или <code>database/dump.sql</code></summary>

Пометьте начальную миграцию как уже применённую и докатите только таблицу `revoked_tokens`:

```bash
alembic stamp 0001_initial_schema
alembic upgrade head
```

*(Примечание: `database/dump.sql` снят с PostgreSQL 18.4 и содержит служебные строки `\restrict` / `SET transaction_timeout = 0;` — для разворачивания проекта на других версиях PostgreSQL рекомендуется использовать именно `alembic upgrade head`.)*

</details>

### 6. Заполнение тестовыми данными

Запустите ORM-сидер (его безопасно запускать повторно — дубликаты не создаются):

```bash
python seed.py
```

Будут добавлены языки (`en`, `ru`, `de`, `es`, `fr`), примеры наборов и слов, а также два тестовых аккаунта с рабочими `bcrypt`-хэшами:

| Email | Пароль |
| :--- | :--- |
| `ilya@example.com` | `password123` |
| `maxim@example.com` | `password123` |

### 7. Запуск сервера разработки

```bash
uvicorn app.main:app --reload
```

После запуска доступны адреса:

- **Swagger UI (интерактивная документация и тестирование):** `http://127.0.0.1:8000/docs`
- **Проверка состояния сервера:** `http://127.0.0.1:8000/health`

> При открытии корневого пути `http://127.0.0.1:8000/` сервер возвращает `{"detail": "Not Found"}` — это ожидаемое поведение, так как клиентская часть (Frontend) ещё не подключена.

## Как работать с API и авторизацией

Все эндпоинты (кроме `/health`, `/docs`, `/api/v1/languages`, `/api/v1/auth/register` и `/api/v1/auth/login`) защищены `JWTAuthMiddleware` и требуют заголовок:

```http
Authorization: Bearer <access_token>
```

**Проверка в Swagger UI:**
1. Вызовите `POST /api/v1/auth/login` с одним из тестовых аккаунтов (`ilya@example.com` / `password123`) и скопируйте `access_token`.
2. Нажмите кнопку **Authorize** в правом верхнем углу `/docs` и вставьте токен (без слова `Bearer`).
3. После вызова `POST /api/v1/auth/logout` токен попадает в `revoked_tokens` и перестаёт приниматься сервером (`401 Unauthorized`).

### Основные эндпоинты (`/api/v1`)

| Группа | Метод | Путь | Описание |
| :--- | :--- | :--- | :--- |
| **Auth** | `POST` | `/api/v1/auth/register` | Регистрация пользователя |
| | `POST` | `/api/v1/auth/login` | Вход и получение JWT |
| | `POST` | `/api/v1/auth/logout` | Выход (добавление токена в blacklist) |
| **Users** | `GET` | `/api/v1/users/me` | Профиль текущего пользователя |
| | `PATCH` | `/api/v1/users/me/password` | Смена пароля |
| **Languages** | `GET` | `/api/v1/languages` | Справочник доступных языков (публичный) |
| **Decks** | `GET` / `POST` | `/api/v1/decks` | Список своих наборов / создание набора |
| | `GET` / `PATCH` / `DELETE` | `/api/v1/decks/{deck_id}` | Просмотр, изменение, удаление своего набора |
| | `GET` / `POST` | `/api/v1/decks/{deck_id}/words` | Карточки набора / привязка слова к набору |
| | `PATCH` / `DELETE` | `/api/v1/decks/{deck_id}/words/{word_id}` | Смена позиции / удаление слова из набора |
| **Words** | `GET` / `POST` | `/api/v1/words` | Поиск по каталогу слов / добавление слова |
| | `GET` / `PATCH` / `DELETE` | `/api/v1/words/{word_id}` | Просмотр, изменение и удаление слова (редактировать/удалять может только автор `created_by`) |

## Частые проблемы при запуске

- **Ошибка подключения к PostgreSQL (`connection refused` / `password authentication failed`):** проверьте, что служба PostgreSQL запущена, база `lexicards` создана, а логин, пароль и порт в `.env` совпадают с вашими локальными настройками.
- **`401 Unauthorized` с сообщением «Токен был отозван»:** после вызова `/api/v1/auth/logout` необходимо заново авторизоваться через `/api/v1/auth/login` и обновить токен в заголовке (или кнопке **Authorize** в Swagger).
- **`400 Bad Request` при добавлении слова в набор:** языковая пара слова (`source_language`, `target_language`) должна строго совпадать с языковой парой набора.