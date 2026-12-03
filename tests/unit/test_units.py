import base64, json, io, re
import pytest
from server import routes as app
from handlers import files
from core import pseudonymization
from handlers.files import label
from openpyxl import Workbook, load_workbook
def req(data, action='inspect', **kw):
    return app.handle(dict(ext='.json', data=base64.b64encode(json.dumps(data).encode()).decode(), action=action, **kw))
def decoded(r):
    return json.loads(base64.b64decode(r['data']))
P = label((None, 'name'))

def test_nested_late():
    data = [{'a': {'b': [1, 2]}}, {'late': 3}]
    assert set(req(data)['fields']) == {label((None, 'a', 'b', None)), label((None, 'late'))}

@pytest.mark.parametrize('name,prefix', [('etunimi', 'Nimi'), ('sukunimi', 'Sukunimi'), ('email', 'Sposti'), ('puhelin', 'Puhelin'), ('student_id', 'Opiskelija'), ('opiskelija', 'Opiskelija'), ('lisatieto', 'Lisatieto'), ('mittari_id', 'Mittari')])
def test_detection(name, prefix):
    assert (app.suggest(name, []) or {}).get('prefix') == prefix

@pytest.mark.parametrize('raw', [b'{', b'NaN', b'Infinity'])
def test_invalid_json(raw):
    with pytest.raises(ValueError):
        app.parse(raw, '.json')

def test_size(monkeypatch):
    monkeypatch.setattr(files, 'LIMIT', 2)
    with pytest.raises(ValueError):
        app.parse(b'[123]', '.json')

def test_conversion():
    raw, ext, n = app.convert([{'a': '=1+1', 'b': 1234567890123456, 'c': {'x': 1}}, {'late': True}], '.json')
    wb = app.parse(raw, ext)
    ws = wb.active
    assert ws['A2'].data_type == 's' and ws['A2'].value == '=1+1'
    assert ws['B2'].value == '1234567890123456'
    assert ws['D3'].value is True
    out, ext, n = app.convert(wb, '.xlsx')
    assert json.loads(out)['Data'][0]['c'] == '{"x": 1}'
