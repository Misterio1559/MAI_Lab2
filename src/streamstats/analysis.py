from .parsers import parse
from .report import RESULT, report

ERRORS = {}
SOURCES = {}

def analyze(files: list[str], form: str, output: str, skip_invalid: bool):
    logs = [i for i in parse(files, form, skip_invalid)]  # 0 - время datetime, 1 - уровень, 2 - источник

    for row in logs:
        date, level, source, = row[0], row[1], row[2]

        RESULT['FIRST'] = min(RESULT['FIRST'], date)

        RESULT['LAST'] = max(RESULT['LAST'], date)

        RESULT[level] += 1

        if level == 'CRITICAL' or level == 'ERROR':
            if source not in ERRORS:
                ERRORS[source] = 0
            ERRORS[source] += 1

        if source not in SOURCES:
            SOURCES[source] = 0
        SOURCES[source] += 1

    errors_count = set(ERRORS.values())

    top_errors = {}
    counter = 0
    while counter < 5 and len(errors_count) > 0:
        for i, value in ERRORS.items():
            if value == max(errors_count):
                top_errors[i] = max(errors_count)
                counter += 1
        errors_count.remove(max(errors_count))

    RESULT['TOP_ERRORS'] = top_errors

    RESULT['SOURCES'] = SOURCES

    report(RESULT, output)