import json
import logging

import pytest

from app.logging_setup import JsonFormatter, setup_logging


@pytest.fixture(autouse=True)
def restore_logger():
    logger = logging.getLogger("taskflow")
    before = (logger.handlers[:], logger.level, logger.propagate)
    yield
    logger.handlers, logger.level, logger.propagate = before[0], before[1], before[2]


@pytest.mark.parametrize("name", ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
def test_level_is_taken_from_setting(name):
    setup_logging(name, "text")
    assert logging.getLogger("taskflow").level == logging.getLevelName(name)


def test_unknown_level_is_rejected():
    with pytest.raises(ValueError, match="LOUD"):
        setup_logging("LOUD", "text")


def test_text_format_has_level_and_message(capsys):
    setup_logging("INFO", "text")
    logging.getLogger("taskflow.demo").warning("диск почти полон")
    out = capsys.readouterr().out
    assert "WARNING" in out
    assert "taskflow.demo: диск почти полон" in out


def test_messages_below_level_are_dropped(capsys):
    setup_logging("ERROR", "text")
    logging.getLogger("taskflow.demo").info("не должно попасть")
    assert capsys.readouterr().out == ""


def test_json_format_is_one_object_per_line(capsys):
    setup_logging("DEBUG", "json")
    logging.getLogger("taskflow.demo").debug("привет")
    entry = json.loads(capsys.readouterr().out)
    assert entry["level"] == "DEBUG"
    assert entry["logger"] == "taskflow.demo"
    assert entry["message"] == "привет"
    assert "exception" not in entry


def test_json_format_includes_traceback():
    try:
        raise RuntimeError("сломалось")
    except RuntimeError:
        record = logging.getLogger("taskflow.demo").makeRecord(
            "taskflow.demo",
            logging.ERROR,
            __file__,
            1,
            "ошибка",
            (),
            __import__("sys").exc_info(),
        )
    entry = json.loads(JsonFormatter().format(record))
    assert "RuntimeError: сломалось" in entry["exception"]
