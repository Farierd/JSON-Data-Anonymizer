import pytest
from core.detection import suggest
from handlers.files import label
from server.routes import handle


@pytest.mark.parametrize('name,prefix', [
    ('student', 'Opiskelija'), ('työntekijä', 'Henkilo'),
    ('employee', 'Henkilo'), ('lisätieto', 'Lisatieto'),
    ('notes', 'Lisatieto'), ('meter_id', 'Mittari'),
    ('device_id', 'Laite'), ('plant_id', 'Laitos'),
    ('sensor_id', 'Sensori'), ('location_id', 'Paikka'), ('Tag', 'Tag'),
])
def test_extended_detection(name, prefix):
    assert suggest(label(('Telemetry Tables', None, 'Columns', None, name)), [])['prefix'] == prefix


@pytest.mark.parametrize('name', ['teho', 'ulko_lt', 'aikaleima', 'voltage', 'has_tag', 'meter_id_count'])
def test_measurements_not_suggested(name):
    assert suggest(label(('mittari_id', name)), []) is None


@pytest.mark.parametrize('request_data', [{}, {'action': None}, {'action': []}, {'action': 'unknown'}, None])
def test_invalid_action_before_parsing(request_data):
    with pytest.raises(ValueError, match='Tuntematon toiminto'):
        handle(request_data)
