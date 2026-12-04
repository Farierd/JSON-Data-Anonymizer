import copy
import json
import pytest
from core import detection
from server.routes import handle

@pytest.fixture
def config_file(tmp_path, monkeypatch):
    config = detection.load_rules()
    path = tmp_path / 'rules.json'
    monkeypatch.setattr(detection, 'RULES_PATH', path)
    detection.save_rules(config)
    return path

@pytest.mark.parametrize('profile,name,expected', [('industry','meter_id','Mittari'),('personal','meter_id',None),('manual','email',None),('it','hostname','Host'),('text','notes','Lisatieto'),('custom','notes',None)])
def test_profiles(profile,name,expected):
    result = detection.suggest(name, [], profile)
    assert (result['prefix'] if result else None) == expected

def test_custom_rule(config_file):
    config = handle({'action':'detection_get'})
    rule = dict(fields=['asset_code'],prefix='Asset',description='Oma',group='custom',match='exact',enabled=True)
    config['rules'].append(rule)
    handle({'action':'detection_save','config':config})
    assert detection.suggest('asset_code', [], 'custom')['prefix'] == 'Asset'
    rule['enabled'] = False
    detection.save_rules(config)
    assert detection.suggest('asset_code', [], 'custom') is None

@pytest.mark.parametrize('change', ['duplicate','prefix','missing','group','enabled'])
def test_invalid_config(config_file,change):
    config = detection.load_rules()
    original = config_file.read_bytes()
    if change == 'duplicate': config['rules'].append(copy.deepcopy(config['rules'][0]))
    elif change == 'prefix': config['rules'][0]['prefix'] = '123'
    elif change == 'missing': del config['rules'][0]['fields']
    elif change == 'group': config['rules'][0]['group'] = 'unknown'
    else: config['rules'][0]['enabled'] = 'yes'
    with pytest.raises(ValueError): detection.save_rules(config)
    assert config_file.read_bytes() == original

@pytest.mark.parametrize('content',[None,'{broken'])
def test_unreadable_config(config_file,content):
    if content is None: config_file.unlink()
    else: config_file.write_text(content)
    with pytest.raises(ValueError): detection.load_rules()

def test_unknown_profile():
    with pytest.raises(ValueError): detection.suggest('email', [], 'unknown')
