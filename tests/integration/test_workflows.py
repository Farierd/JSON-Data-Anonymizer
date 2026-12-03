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

@pytest.mark.parametrize('method,expected', [('mask', 'M****'), ('fixed', 'X'), ('empty', ''), ('keep', 'Matti'), ('remove', None)])
def test_methods(method, expected):
    r = req([{'name': 'Matti', 'other': 4}], 'mask', fields={P: {'method': method, 'value': 'X'}})
    row = decoded(r)[0]
    assert row['other'] == 4
    if method == 'remove':
        assert 'name' not in row
    else:
        assert row['name'] == expected
    assert not r['mapping']

@pytest.mark.parametrize('digits', [6, 8, 12, 16])
@pytest.mark.parametrize('method', ['random', 'sequence'])
def test_roundtrip(digits, method):
    data = [{'name': v} for v in ['Matti', 'Matti', 'Liisa', 123, True, None]]
    r = req(data, 'mask', digits=digits, fields={P: {'method': method, 'value': 'Nimi'}})
    out = decoded(r)
    assert out[0] == out[1]
    assert len({x['name'] for x in out[:5]}) == 4
    assert re.fullmatch('Nimi\\d{' + str(digits) + '}', out[0]['name'])
    assert decoded(req(out, 'restore', mapping=r['mapping'])) == data
    assert r['report']['new_tokens'] == 4 and r['report']['reused_tokens'] == 1

def test_collision(monkeypatch):
    vals = iter([1, 1, 2])
    monkeypatch.setattr(pseudonymization.secrets, 'randbelow', lambda n: next(vals))
    r = req([{'name': 'A'}, {'name': 'B'}], 'mask', fields={P: 'Nimi'}, digits=6)
    assert [x['name'] for x in decoded(r)] == ['Nimi000001', 'Nimi000002']

def test_mapping_reuse():
    r = req([{'name': 'A'}], 'mask', fields={P: 'Nimi'})
    s = req([{'name': 'A'}], 'mask', fields={P: 'Nimi'}, mapping=r['mapping'])
    assert decoded(r) == decoded(s)

def test_preview():
    r = req([{'name': 'A'}], 'preview', fields={P: 'Nimi'})
    assert json.loads(r['after']) == decoded(r)
    assert json.loads(r['before']) == [{'name': 'A'}]

@pytest.mark.parametrize('digits', [0, 4, 99])
def test_invalid_digits(digits):
    with pytest.raises(ValueError):
        req([{'name': 'A'}], 'mask', fields={P: 'Nimi'}, digits=digits)

def test_invalid_prefix():
    with pytest.raises(ValueError):
        req([{'name': 'A'}], 'mask', fields={P: '=bad'})

def test_duplicate_mapping():
    with pytest.raises(ValueError):
        req([], 'restore', mapping={'["N",1]': 'N1', '["N",2]': 'N1'})

def test_excel_roundtrip():
    wb = Workbook()
    ws = wb.active
    ws.append(['name', 'formula'])
    ws.append(['Matti', '=1+1'])
    wb.create_sheet('Other').append(['name'])
    wb['Other'].append(['Matti'])
    mapping = {}
    raw, r = app.process(wb, '.xlsx', {'name': {'method': 'random', 'value': 'Nimi'}}, mapping, False, 12)
    wb = app.parse(raw, '.xlsx')
    assert wb.active['B2'].data_type == 'f'
    assert wb.active['A2'].value == wb['Other']['A2'].value
    raw, r = app.process(wb, '.xlsx', {}, mapping, True, 12)
    wb = app.parse(raw, '.xlsx')
    assert wb.active['A2'].value == 'Matti'
    wb.close()

def test_report_no_values():
    r = req([{'name': 'SecretValue'}], 'mask', fields={P: 'Nimi'})
    assert 'SecretValue' not in json.dumps(r['report'])
    assert r['report']['changed'] == 1

def test_unknown_action():
    with pytest.raises(ValueError):
        req([{'name': 'A'}], 'unknown', fields={P: 'Nimi'})
