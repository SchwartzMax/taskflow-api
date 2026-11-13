import json
import logging
import sys

TEXT_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def setup_logging(level: str, fmt: str) -> None:
    """Настраивает логгер приложения `taskflow`; остальные библиотеки не трогает."""
    numeric = logging.getLevelNamesMapping().get(level)
    if numeric is None:
        raise ValueError(f"неизвестный уровень логов: {level}")

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter() if fmt == "json" else logging.Formatter(TEXT_FORMAT))

    logger = logging.getLogger("taskflow")
    logger.handlers = [handler]
    logger.setLevel(numeric)
    logger.propagate = False
