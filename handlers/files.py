import io
import json
import zipfile
from openpyxl import load_workbook
from openpyxl.xml import DEFUSEDXML

LIMIT = 20 * 1024 * 1024

def parse(raw, ext):
    if len(raw) > LIMIT:
        raise ValueError('Tiedosto on liian suuri (20 Mt).')
    if ext == '.json':
        return json.loads(raw.decode('utf-8-sig'), parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Virheellinen JSON-luku.')))
    if ext != '.xlsx':
        raise ValueError('Valitse JSON tai XLSX.')
    if not DEFUSEDXML:
        raise ValueError('Asenna defusedxml.')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if sum((i.file_size for i in z.infolist())) > 100 * 1024 * 1024 or len(z.infolist()) > 5000:
            raise ValueError('Excel-tiedosto on liian suuri purettuna.')
    return load_workbook(io.BytesIO(raw), keep_links=False)

def label(p):
    return '$' + ''.join(('[]' if k is None else '[' + json.dumps(k, ensure_ascii=False) + ']' for k in p))

def leaves(data, ext):
    if ext == '.json':

        def walk(v, p=()):
            if isinstance(v, dict):
                for k, x in v.items():
                    yield from walk(x, p + (k,))
            elif isinstance(v, list):
                for x in v:
                    yield from walk(x, p + (None,))
            else:
                yield (label(p), v)
        yield from walk(data)
    else:
        for ws in data.worksheets:
            for c in ws[1]:
                if c.value is not None:
                    yield (str(c.value), None)
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    if c.data_type != 'f' and c.value is not None:
                        yield (str(ws.cell(1, c.column).value), c.value)
