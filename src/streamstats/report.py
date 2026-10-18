import datetime
import json

RESULT = {'DEBUG': 0, 'INFO': 0, 'WARNING': 0, 'ERROR': 0, 'CRITICAL': 0, 'SKIPPED': 0,
          "LAST": datetime.datetime.min.replace(tzinfo=datetime.UTC),
          "FIRST": datetime.datetime.max.replace(tzinfo=datetime.UTC)}

def report(data: dict, output: str):
    with open(output, "w", encoding="utf-8") as f:
        json.dump(data, f, default=default, ensure_ascii=False, indent=2)


def default(o):
    if isinstance(o, datetime.datetime):
        return o.isoformat()
    else:
        return o