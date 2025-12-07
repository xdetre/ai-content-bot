import sys
import os
from logging.config import fileConfig

# Добавляем корневую директорию в путь
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import engine_from_config, pool
from alembic import context
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Импортируем Base и модели для регистрации метаданных
from backend.app.models.models import Base

# Это объект конфигурации Alembic
config = context.config

# Подставляем переменные окружения в URL базы данных
# Если DB_HOST=postgres, но мы не в Docker (не можем резолвить postgres), используем localhost
db_user = os.getenv("DB_USER", "content_user")
db_pass = os.getenv("DB_PASS", "qwer321")
db_host_env = os.getenv("DB_HOST", "localhost")
# Если хост "postgres" (Docker), но мы не в Docker сети, используем localhost
if db_host_env == "postgres":
    import socket
    try:
        socket.gethostbyname("postgres")
        db_host = "postgres"  # Мы в Docker сети
    except socket.gaierror:
        db_host = "localhost"  # Мы локально, используем localhost
else:
    db_host = db_host_env
db_port = os.getenv("DB_PORT", "5432")
db_name = os.getenv("DB_NAME", "ai_content_bot")

# Формируем URL для синхронного подключения (psycopg2)
db_url = f"postgresql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"
config.set_main_option("sqlalchemy.url", db_url)

# Логирование Alembic
if config.config_file_name:
    fileConfig(config.config_file_name)

# Метаданные моделей
target_metadata = Base.metadata


def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode."""
    # Используем URL, установленный в env.py
    connectable = engine_from_config(
        {"sqlalchemy.url": db_url},
        prefix='sqlalchemy.',
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
