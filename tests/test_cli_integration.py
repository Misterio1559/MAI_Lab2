from datetime import datetime

from .conftest import Report, run_cli, write_csv, write_jsonl


def analyze(cli_env, tmp_path, files, fmt="jsonl", extra=(), output_name="report.json"):
    output = tmp_path / output_name
    args = [
        "analyze",
        *[str(f) for f in files],
        "--format",
        fmt,
        "--output",
        str(output),
        *extra,
    ]
    proc = run_cli(args, env=cli_env, cwd=tmp_path)
    return proc, output


def combined(proc):
    return (proc.stdout or "") + "\n" + (proc.stderr or "")


def test_cli_creates_report_in_new_directory(tmp_path, cli_env):
    source = write_jsonl(
        tmp_path / "one.jsonl",
        [
            {
                "timestamp": "2026-10-07T12:00:00+00:00",
                "level": "INFO",
                "source": "loader",
                "message": "ok",
            }
        ],
    )
    output = tmp_path / "nested" / "report.json"
    output.parent.mkdir()

    proc = run_cli(
        ["analyze", str(source), "--format", "jsonl", "--output", str(output)],
        env=cli_env,
        cwd=tmp_path,
    )

    assert proc.returncode == 0, combined(proc)
    assert output.exists()
    report = Report.load(output)
    assert report.total == 1


def test_multiple_files_unicode_and_timezones(tmp_path, cli_env):
    f1 = write_jsonl(
        tmp_path / "f1.jsonl",
        [
            {
                "timestamp": "2026-10-07T12:00:00+03:00",  # 09:00Z
                "level": "INFO",
                "source": "loader",
                "message": "Начало",
            },
            {
                "timestamp": "2026-10-07T10:30:00+00:00",
                "level": "ERROR",
                "source": "db",
                "message": "Ошибка",
            },
            {
                "timestamp": "2026-10-07T08:00:00+00:00",
                "level": "CRITICAL",
                "source": "db",
                "message": "Критично",
            },
        ],
    )
    f2 = write_jsonl(
        tmp_path / "f2.jsonl",
        [
            {
                "timestamp": "2026-10-07T07:00:00+00:00",
                "level": "WARNING",
                "source": "Источник-2",
                "message": "Предупреждение",
            },
            {
                "timestamp": "2026-10-07T13:00:00+03:00",
                "level": "ERROR",
                "source": "Источник-2",
                "message": "Ошибка",
            },
        ],
    )

    proc, output = analyze(cli_env, tmp_path, [f1, f2])

    assert proc.returncode == 0, combined(proc)
    report = Report.load(output)

    assert report.total == 5
    assert report.levels["DEBUG"] == 0
    assert report.levels["INFO"] == 1
    assert report.levels["WARNING"] == 1
    assert report.levels["ERROR"] == 2
    assert report.levels["CRITICAL"] == 1

    assert report.sources["loader"] == 1
    assert report.sources["db"] == 2
    assert report.sources["Источник-2"] == 2

    assert report.top_errors["db"] == 2
    assert report.top_errors["Источник-2"] == 1

    assert report.first == datetime.fromisoformat("2026-10-07T07:00:00+00:00")
    assert report.last == datetime.fromisoformat("2026-10-07T10:30:00+00:00")


def test_empty_file_report_does_not_crash(tmp_path, cli_env):
    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")

    proc, output = analyze(cli_env, tmp_path, [empty])

    assert proc.returncode == 0, combined(proc)
    report = Report.load(output)
    assert report.total == 0
    assert all(report.levels[level] == 0 for level in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"))


def test_corrupted_jsonl(tmp_path, cli_env):
    bad = tmp_path / "bad.jsonl"
    bad.write_text(
        '{"timestamp":"2026-10-07T12:00:00+00:00","level":"INFO","source":"a","message":"ok"}\n'
        "not a json\n",
        encoding="utf-8",
    )

    proc, _ = analyze(cli_env, tmp_path, [bad])

    assert proc.returncode == 2, combined(proc)
    text = combined(proc)
    assert 'Неверный формат файла' in text or str(bad) in text


def test_corrupted_jsonl_skip_invalid_warns_and_counts_skipped(tmp_path, cli_env):
    bad = tmp_path / "bad.jsonl"
    bad.write_text(
        '{"timestamp":"2026-10-07T12:00:00+00:00","level":"INFO","source":"a","message":"ok"}\n'
        "not a json\n"
        '{"timestamp":"2026-10-07T12:01:00+00:00","level":"INFO","source":"a","message":"ok2"}\n',
        encoding="utf-8",
    )

    proc, output = analyze(cli_env, tmp_path, [bad], extra=["--skip-invalid"])

    assert proc.returncode == 0, combined(proc)
    text = combined(proc)
    assert "WARNING" in text.upper()
    report = Report.load(output)
    assert report.skipped == 1
    assert report.total == 2


def test_corrupted_csv_default_mode_exit_2(tmp_path, cli_env):
    bad = tmp_path / "bad.csv"
    write_csv(
        bad,
        [
            {
                "timestamp": "2026-10-07T12:00:00+00:00",
                "level": "INFO",
                "source": "",
                "message": "пустой источник",
            }
        ],
    )

    proc, _ = analyze(cli_env, tmp_path, [bad], fmt="csv")

    assert proc.returncode == 2, combined(proc)
    assert "Не указан источник логов или неверная структура csv файла" in combined(proc)


def test_corrupted_csv_skip_invalid_counts_skipped(tmp_path, cli_env):
    bad = tmp_path / "bad.csv"
    write_csv(
        bad,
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

    proc, output = analyze(cli_env, tmp_path, [bad], fmt="csv", extra=["--skip-invalid"])

    assert proc.returncode == 0, combined(proc)
    report = Report.load(output)
    assert report.skipped == 1
    assert report.total == 2


def test_top5_error_sources_has_exactly_five_items(tmp_path, cli_env):
    records = []
    for count in range(7, 0, -1):
        source = f"s{8 - count}"  # s1=7, s2=6, ..., s7=1
        for _ in range(count):
            records.append(
                {
                    "timestamp": "2026-10-07T12:00:00+00:00",
                    "level": "ERROR",
                    "source": source,
                    "message": "err",
                }
            )

    path = write_jsonl(tmp_path / "many_errors.jsonl", records)
    proc, output = analyze(cli_env, tmp_path, [path])

    assert proc.returncode == 0, combined(proc)
    report = Report.load(output)
    top = report.top_errors

    assert len(top) == 5
    assert top["s1"] == 7
    assert top["s2"] == 6
    assert top["s3"] == 5
    assert top["s4"] == 4
    assert top["s5"] == 3
    assert "s6" not in top
    assert "s7" not in top


def test_unsupported_format_exit_2(tmp_path, cli_env):
    path = write_jsonl(
        tmp_path / "one.jsonl",
        [
            {
                "timestamp": "2026-10-07T12:00:00+00:00",
                "level": "INFO",
                "source": "a",
                "message": "ok",
            }
        ],
    )

    proc, _ = analyze(cli_env, tmp_path, [path], fmt="xml")

    assert proc.returncode == 2, combined(proc)


def test_cli_help(tmp_path, cli_env):
    proc = run_cli(["--help"], env=cli_env, cwd=tmp_path)

    assert proc.returncode == 0, combined(proc)
    assert "usage" in proc.stdout.lower()