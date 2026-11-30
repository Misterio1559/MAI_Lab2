import argparse
import json
from sys import exit

from .analysis import analyze
from .errors import *


def main():
    parser = argparse.ArgumentParser(
        description='Потоковый анализатор файлов. Выводит JSONL-отсчёт.')

    parser.add_argument('mode', type=str,
                        help="Режим работы программы. analyze - анализ файлов")
    parser.add_argument('INPUT', nargs='+', type=str, help="Файлы для анализа")

    parser.add_argument('--format', dest='format', type=str, choices=("csv", "jsonl"), help="Формат файлов (jsonl|csv), по умолчанию jsonl", default='jsonl')

    parser.add_argument("--output", dest='output', type=str, help="Файл вывода результатов анализа", required=True)

    parser.add_argument('--skip-invalid', dest='skip_invalid', action="store_true",
                        help='Пропускать ли неправильно введённые строки (Только для JSONL')

    args = parser.parse_args()

    if args.mode.lower() == 'analyze':
        try:
            analyze(args.INPUT, args.format.lower(), args.output, args.skip_invalid)
            print("Успешно")
            exit(0)
        except (FileFormatError, FileNameError, StreamFormatError, StreamEventError, StreamStatsError, json.JSONDecodeError, UnicodeDecodeError, Exception)  as e:
            if isinstance(e, ValueError):
                print("Ошибка представления времени.", e)
            elif isinstance(e, UnicodeDecodeError):
                print("Ошибка декодирования.", e)
            else:
                print(e)
                exit(2)
    else:
        print("Неизвестный режим")
        exit(2)


if "__main__" == __name__:
    main()