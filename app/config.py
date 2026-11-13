import os

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg://taskflow:taskflow@localhost:5432/taskflow",
)

# CRITICAL, ERROR, WARNING, INFO или DEBUG
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
# text — строка для чтения глазами, json — по объекту на строку для сборщиков логов
LOG_FORMAT = os.environ.get("LOG_FORMAT", "text").lower()

API_TITLE = "TaskFlow API"
API_VERSION = "1.0.0"
