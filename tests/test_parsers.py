import json

import pytest

from streamstats.errors import StreamStatsError
from streamstats.parsers import parse

from .conftest import write_csv, write_jsonl


def test_jsonl_parser_reads_valid_events(tmp_path):
    path = tmp_path / "events.jsonl"
    write_jsonl(
        path,
        [
            {
                "timestamp": "2026-10-07T12:00:00+03:00",
                "level": "INFO",
                "source": "loader",
                "message": "Начало чтения",
            },
            {
                "timestamp": "2026-10-07T12:01:00+03:00",
                "level": "ERROR",
                "source": "db",
                "message": "Ошибка",
            },
        ],
    )

    events = list(parse([str(path)], "jsonl", False))

    assert len(events) == 2
    assert events[0][1] == "INFO"
    assert events[1][2] == "db"


def test_csv_parser_reads_quoted_comma_and_header(tmp_path):
    path = tmp_path / "events.csv"
    write_csv(
        path,
        [
            {
                "timestamp": "2026-10-07T12:00:00+03:00",
                "level": "INFO",
                "source": "loader",
                "message": "Книги, чтение",
            },
            {
                "timestamp": "2026-10-07T12:01:00+03:00",
                "level": "WARNING",
                "source": "loader",
                "message": "Ещё событие",
            },
        ],
    )

    events = parse([str(path)], "csv", False)

    assert len(events) == 2
    assert events[0][2] == "loader"


def test_empty_jsonl_file_gives_no_events(tmp_path):
    path = tmp_path / "empty.jsonl"
    path.write_text("", encoding="utf-8")

    assert list(parse([str(path)], "jsonl", False)) == []


def test_corrupted_jsonl_line_stops_by_default(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text(
        '{"timestamp":"2026-10-07T12:00:00+00:00","level":"INFO","source":"a","message":"ok"}\n'
        "bad json\n",
        encoding="utf-8",
    )

    with pytest.raises(StreamStatsError):
        list(parse([str(path)], "jsonl", False))


def test_corrupted_jsonl_line_is_skipped_when_requested(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text(
        '{"timestamp":"2026-10-07T12:00:00+00:00","level":"INFO","source":"a","message":"ok"}\n'
        "not a json\n"
        '{"timestamp":"2026-10-07T12:01:00+00:00","level":"INFO","source":"a","message":"ok2"}\n',
        encoding="utf-8",
    )

    events = list(parse([str(path)], "jsonl", True))

    assert len(events) == 2


def test_corrupted_csv_line_stops_by_default(tmp_path):
    path = tmp_path / "bad.csv"
    write_csv(
        path,
        [
            {
                "timestamp": "2026-10-07T12:00:00+00:00",
                "level": "INFO",
                "source": "",
                "message": "пустой источник",
            }
        ],
    )

    with pytest.raises(StreamStatsError):
        list(parse([str(path)], "csv", False))


def test_corrupted_csv_line_is_skipped_when_requested(tmp_path):
    path = tmp_path / "bad.csv"
    write_csv(
        path,
        [
            {
                "timestamp": "2026-10-07T12:00:00+00:00",
                "level": "INFO",
                "source": "a",
                "message": "ok",
            },
            {
                "timestamp": "2026-10-07T12:01:00+00:00",
                "level": "INFO",
                "source": "",
                "message": "bad",
            },
            {
                "timestamp": "2026-10-07T12:02:00+00:00",
                "level": "INFO",
                "source": "a",
                "message": "ok2",
            },
        ],
    )

    events = list(parse([str(path)], "csv", True))

    assert len(events) == 2


@pytest.mark.parametrize(
    "record",
    [
        {
            "timestamp": "2026-10-07T12:00:00+00:00",
            "level": "INFO",
            "message": "нет source",
        },
        {
            "timestamp": "2026-10-07T12:00:00+00:00",
            "level": "INFO",
            "source": "",
            "message": "пустой source",
        },
        {
            "timestamp": "2026-10-07T12:00:00+00:00",
            "level": "INFO",
            "source": "a",
            "message": 123,
        },
        {
            "timestamp": "2026-10-07T12:00:00+00:00",
            "level": "TRACE",
            "source": "a",
            "message": "неверный уровень",
        },
        {
            "timestamp": "not-a-date",
            "level": "INFO",
            "source": "a",
            "message": "неверное время",
        },
    ],
)
def test_parser_rejects_invalid_event(tmp_path, record):
    path = tmp_path / "invalid.jsonl"
    path.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")

    with pytest.raises(StreamStatsError):
        list(parse([str(path)], "jsonl", False))