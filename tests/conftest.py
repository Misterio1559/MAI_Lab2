from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def write_jsonl(path: Path, records: list[dict]) -> Path:
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in records)
    if records:
        text += "\n"
    path.write_text(text, encoding="utf-8")
    return path


def write_csv(
    path: Path,
    rows: list[dict],
    fieldnames: tuple[str, ...] = ("timestamp", "level", "source", "message"),
) -> Path:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def run_cli(args: list[str], env: dict[str, str], cwd: Path | None = None):
    return subprocess.run(
        [sys.executable, "-m", "streamstats", *args],
        capture_output=True,
        check=False,
        text=True,
        env=env,
        cwd=cwd,
    )


@pytest.fixture
def cli_env() -> dict[str, str]:
    env = os.environ.copy()
    old = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(SRC) + (os.pathsep + old if old else "")
    return env


def _first_present(data: dict, names: tuple[str, ...]):
    for name in names:
        if name in data:
            return data[name]
    return None


def _to_int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _as_count_map(value) -> dict[str, int]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return {str(k): _to_int(v) for k, v in value.items()}
    if isinstance(value, list):
        result: dict[str, int] = {}
        for item in value:
            if isinstance(item, dict):
                source = item.get("source") or item.get("name") or item.get("key")
                count = item.get("count", item.get("errors", item.get("value", 0)))
                if source is not None:
                    result[str(source)] = _to_int(count)
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                result[str(item[0])] = _to_int(item[1])
            elif isinstance(item, str):
                result[item] = result.get(item, 0) + 1
        return result
    return {}


def _parse_dt(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return value
    return value


class Report:
    def __init__(self, data: dict):
        self.data = data

    @classmethod
    def load(cls, path: Path) -> Report:
        return cls(json.loads(path.read_text(encoding="utf-8")))

    @property
    def total(self) -> int:
        raw = _first_present(
            self.data,
            ("total", "total_events", "events_total", "TOTAL", "events"),
        )
        if raw is not None:
            return _to_int(raw)
        return sum(self.levels.values())

    @property
    def levels(self) -> dict[str, int]:
        raw = _first_present(
            self.data,
            ("levels", "level_counts", "LEVELS", "by_level"),
        )
        if raw is None:
            raw = {level: self.data.get(level, 0) for level in LEVELS}
        result = {level: 0 for level in LEVELS}
        result.update(_as_count_map(raw))
        return result

    @property
    def sources(self) -> dict[str, int]:
        raw = _first_present(
            self.data,
            ("sources", "source_counts", "SOURCES", "by_source"),
        )
        return _as_count_map(raw)

    @property
    def top_errors(self) -> dict[str, int]:
        raw = _first_present(
            self.data,
            ("top_errors", "top_error_sources", "TOP_ERRORS", "top_sources_errors"),
        )
        return _as_count_map(raw)

    @property
    def skipped(self) -> int:
        raw = _first_present(
            self.data,
            ("skipped", "SKIPPED", "skipped_lines", "invalid_lines"),
        )
        return _to_int(raw)

    @property
    def first(self):
        return _parse_dt(
            _first_present(
                self.data,
                ("first", "first_timestamp", "FIRST", "first_ts", "min_timestamp"),
            )
        )

    @property
    def last(self):
        return _parse_dt(
            _first_present(
                self.data,
                ("last", "last_timestamp", "LAST", "last_ts", "max_timestamp"),
            )
        )