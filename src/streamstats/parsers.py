import csv
import json
from datetime import datetime
from os import path

from .errors import (
    FileFormatError,
    FileNameError,
    StreamEventError,
    StreamFormatError,
    StreamStatsError,
    StreamTimeError,
)
from .report import RESULT


def parse(files: list[str], form: str, skip_invalid: bool) -> list:
    for i in files:
        if not path.exists(i):
            raise FileNameError(f"Файл {i} не найден")
    logs = []

    if form == 'jsonl':
        for i in files:
            count = 0
            with open(i, 'r', encoding='UTF-8') as file:
                for line in file:
                    count += 1
                    try:

                        data = json.loads(line)

                        logs.append(check_row(data))

                    except (ValueError, json.decoder.JSONDecodeError, StreamFormatError, Exception) as e:
                        if skip_invalid:
                            RESULT['SKIPPED'] += 1
                            print(f"WARNING ОШИБКА ЧТЕНИЯ. Файл: {i}. Строка: {count}: " + line)
                        else:
                            if ValueError == type(e):
                                raise StreamTimeError(f"Неверный формат времени. Файл: {i}. Строка: {count}")
                            if json.decoder.JSONDecodeError == type(e):
                                raise FileFormatError(f"Неверный формат файла. Файл: {i}. Строка: {count}")
                            if isinstance(StreamFormatError, type(e)):
                                StreamFormatError(f"Неверный формат строки. Файл: {i}. Строка: {count}")
                            else:
                                raise Exception(f"Файл: {i}. Строка: {count}")

    elif form == 'csv':
        for i in files:
            with open(i, 'r', newline='', encoding='UTF-8') as file:
                reader = csv.DictReader(file)
                count = 0
                for data in reader:
                    count += 1
                    try:
                        logs.append(check_row(data))
                    except (ValueError, StreamEventError, StreamStatsError,
                            UnicodeDecodeError, StreamFormatError, Exception) as e:
                        if skip_invalid:
                            RESULT['SKIPPED'] += 1
                            # Вывести предупреждение в лог
                        else:
                            if isinstance(ValueError, type(e)):
                                raise StreamTimeError(f"Неверный формат времени. Файл: {i}. Строка: {count}")
                            if isinstance(StreamFormatError, type(e)):
                                StreamFormatError(f"Неверный формат строки. Файл: {i}. Строка: {count}")
                            raise
    else:
        raise FileFormatError("Неподдерживаемый формат файла")
    return logs

def check_row(row: dict[str, str]) -> list:
    if set(row.keys()) == {'timestamp', 'level', 'source', 'message'}:

        date = datetime.fromisoformat(row['timestamp'])  # Если формат неправильный, то выдаст ValueError

        if not row['level'] in ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']:
            raise StreamEventError(f"Неверный тип {row['level']}")

        if len(row['source']) == 0:
            raise StreamStatsError('Не указан источник логов или неверная структура csv файла')

        if type(row['message']) != str:
            raise StreamFormatError("Неверный формат поля message")

        return [date, row['level'], row['source']]
    else:
        raise StreamFormatError(f"Неверный формат строки.")
