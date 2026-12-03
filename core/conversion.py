import io
import json
import math
from datetime import date, datetime, time as clocktime, timedelta
from openpyxl import Workbook

def convert(data, ext):
    if ext == '.json':
        rows = data if isinstance(data, list) else [data]
        if not all((isinstance(row, dict) for row in rows)):
            rows = [{'arvo': row} for row in rows]
        headers = list(dict.fromkeys((k for row in rows for k in row)))
        if len(headers) > 16384 or len(rows) > 1048575 or len(headers) * len(rows) > 1000000:
            raise ValueError('Aineisto ylittaa muunnoksen taulukkorajat.')
        wb = Workbook()
        ws = wb.active
        ws.title = 'Data'

        def put(r, c, value):
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False, allow_nan=False)
            if isinstance(value, int) and (not isinstance(value, bool)) and (abs(value) >= 10 ** 15):
                value = str(value)
            if isinstance(value, float) and (not math.isfinite(value)):
                raise ValueError('Luku ei ole kelvollinen Excel-arvo.')
            if isinstance(value, str) and len(value) > 32767:
                raise ValueError('Excel-solun tekstiraja (32767) ylittyy.')
            cell = ws.cell(r, c, value)
            if isinstance(value, str):
                cell.data_type = 's'
        for c, k in enumerate(headers, 1):
            put(1, c, k)
        for r, row in enumerate(rows, 2):
            for c, k in enumerate(headers, 1):
                put(r, c, row.get(k))
        out = io.BytesIO()
        wb.save(out)
        wb.close()
        return (out.getvalue(), '.xlsx', len(rows))
    result = {}
    count = 0
    try:
        for ws in data.worksheets:
            if ws.max_row * ws.max_column > 1000000:
                raise ValueError('Excel-valilehti ylittaa miljoonan solun rajan.')
            headers = []
            used = set()
            for i, c in enumerate(ws[1], 1):
                base = str(c.value) if c.value is not None else f'Sarake_{i}'
                name = base
                n = 2
                while name in used:
                    name = f'{base}_{n}'
                    n += 1
                used.add(name)
                headers.append(name)
            rows = []
            for row in ws.iter_rows(min_row=2):
                if all((c.value is None for c in row)):
                    continue
                values = {}
                for key, c in zip(headers, row):
                    v = c.value
                    if isinstance(v, (date, datetime, clocktime)):
                        v = v.isoformat()
                    elif isinstance(v, timedelta):
                        v = str(v)
                    values[key] = v
                rows.append(values)
            result[ws.title] = rows
            count += len(rows)
    finally:
        data.close()
    return (json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False).encode(), '.json', count)
