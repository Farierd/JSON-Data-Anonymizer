import base64
import json
import re

import pytest

from handlers.files import label
from server.routes import handle

PATH = label(('Columns', None, 'Tag'))


def request(data, action='mask', **kwargs):
    return handle(dict(ext='.json', action=action, data=base64.b64encode(json.dumps(data).encode()).decode(), **kwargs))


def decoded(result):
    return json.loads(base64.b64decode(result['data']))


def rule(**kwargs):
    return {PATH: dict(method='partial', value='Kohde', separator=' - ', part='first', occurrence='first') | kwargs}


def test_partial_roundtrip():
    data = {'Columns': [{'Tag': 'Verkko - teho'}, {'Tag': 'Verkko - ulko_lt'}, {'Name': 'aikaleima'}]}
    result = request(data, fields=rule(), digits=6)
    out = decoded(result)
    first, second = [x['Tag'] for x in out['Columns'][:2]]
    assert re.fullmatch(r'Kohde\d{6} - teho', first)
    assert first.split(' - ')[0] == second.split(' - ')[0]
    assert decoded(request(out, 'restore', mapping=result['mapping'])) == data
    assert result['report']['new_tokens'] == 1
    assert result['report']['methods']['partial'] == 2
    assert decoded(request(data, fields=rule(), digits=6, mapping=result['mapping'])) == out


@pytest.mark.parametrize('part,occurrence,pattern', [('first','last',r'Kohde\d{6}/c'), ('last','first',r'a/Kohde\d{6}'), ('last','last',r'a/b/Kohde\d{6}')])
def test_split(part, occurrence, pattern):
    data = {'Columns': [{'Tag': 'a/b/c'}]}
    result = request(data, fields=rule(separator='/', part=part, occurrence=occurrence), digits=6)
    assert re.fullmatch(pattern, decoded(result)['Columns'][0]['Tag'])
    assert decoded(request(decoded(result), 'restore', mapping=result['mapping'])) == data


@pytest.mark.parametrize('value', ['missing', 42, ' - suffix'])
def test_invalid_value(value):
    with pytest.raises(ValueError):
        request({'Columns': [{'Tag': value}]}, fields=rule())


def test_empty_separator():
    with pytest.raises(ValueError):
        request({'Columns': [{'Tag': 'a - b'}]}, fields=rule(separator=''))


def test_excel_partial():
    import io
    from openpyxl import Workbook, load_workbook

    wb = Workbook()
    wb.active.append(['Tag', 'teho'])
    wb.active.append(['Verkko - KL_teho', 42])
    stream = io.BytesIO()
    wb.save(stream)
    result = handle(dict(ext='.xlsx', action='mask', data=base64.b64encode(stream.getvalue()).decode(), fields={'Tag': rule()[PATH]}, digits=6))
    masked = load_workbook(io.BytesIO(base64.b64decode(result['data'])))
    assert re.fullmatch(r'Kohde\d{6} - KL_teho', masked.active['A2'].value)
    assert masked.active['B2'].value == 42
    restored = handle(dict(ext='.xlsx', action='restore', data=result['data'], mapping=result['mapping']))
    assert load_workbook(io.BytesIO(base64.b64decode(restored['data']))).active['A2'].value == 'Verkko - KL_teho'
