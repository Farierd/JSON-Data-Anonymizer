import json
import re
import os
import tempfile
from pathlib import Path

RULES_PATH = Path(__file__).resolve().parents[1] / 'config' / 'detection_rules.json'
GROUPS = ('personal', 'industry', 'text', 'it', 'custom')
PROFILES = ('all', 'manual', *GROUPS)


def normalize(value):
    return re.sub('[^a-z0-9]', '', value.lower().translate(str.maketrans('äöå', 'aoa')))


def validate(config):
    if not isinstance(config, dict) or config.get('version') != 1 or not isinstance(config.get('rules'), list) or len(config['rules']) > 500:
        raise ValueError('Virheellinen tunnistussääntötiedosto.')
    seen = set()
    for rule in config['rules']:
        if not isinstance(rule, dict):
            raise ValueError('Virheellinen tunnistussääntö.')
        names = rule.get('fields')
        prefix = rule.get('prefix')
        description = rule.get('description')
        if (not isinstance(names, list) or not 1 <= len(names) <= 100 or
                not isinstance(prefix, str) or not 1 <= len(prefix) <= 64 or not prefix[0].isalpha() or
                not all(c.isalnum() or c == '_' for c in prefix) or
                not isinstance(description, str) or not 1 <= len(description) <= 500 or
                rule.get('group') not in GROUPS or rule.get('match') not in ('exact', 'suffix') or
                type(rule.get('enabled')) is not bool):
            raise ValueError('Virheellinen tunnistussääntö.')
        for name in names:
            if not isinstance(name, str) or len(name) > 200 or not normalize(name):
                raise ValueError('Virheellinen kenttänimi.')
            key = (rule['match'], normalize(name))
            if key in seen:
                raise ValueError('Päällekkäinen tunnistussääntö: ' + name)
            seen.add(key)
    return config


def load_rules():
    try:
        return validate(json.loads(RULES_PATH.read_text(encoding='utf-8')))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError('Tunnistussääntötiedoston lukeminen epäonnistui.') from exc


def save_rules(config):
    validate(config)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=RULES_PATH.parent, delete=False) as stream:
            temp = stream.name
            json.dump(config, stream, ensure_ascii=False, indent=4)
        os.replace(temp, RULES_PATH)
    except OSError as exc:
        raise ValueError('Tunnistussääntöjen tallennus epäonnistui.') from exc
    finally:
        if temp and os.path.exists(temp):
            os.unlink(temp)
    return config


def suggest(path, values, profile='all', config=None):
    if profile not in PROFILES:
        raise ValueError('Tuntematon tunnistusprofiili.')
    if profile == 'manual':
        return None
    config = load_rules() if config is None else config
    leaf = path
    if path.startswith('$['):
        keys = re.findall(r'\[("(?:[^"\\]|\\.)*")\]', path)
        if keys:
            leaf = json.loads(keys[-1])
    leaf, name = normalize(leaf), normalize(path)
    for rule in config['rules']:
        if not rule['enabled'] or profile not in ('all', rule['group']):
            continue
        names = [normalize(n) for n in rule['fields']]
        if (leaf in names if rule['match'] == 'exact' else any(name.endswith(n) for n in names)):
            return {'prefix': rule['prefix'], 'reason': rule['description']}
    if profile in ('all', 'personal'):
        for v in values:
            if not isinstance(v, str):
                continue
            if re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', v):
                return {'prefix': 'Sposti', 'reason': 'Sähköpostin muoto'}
            if re.fullmatch(r'\d{6}[+\-ABCDEFYXWVU]\d{3}[0-9A-Z]', v):
                return {'prefix': 'Hetu', 'reason': 'Henkilötunnuksen muoto (ei tarkistettu)'}
            if re.fullmatch(r'(?:\+358|0)[0-9 ()-]{6,15}', v):
                return {'prefix': 'Puhelin', 'reason': 'Mahdollinen puhelinnumero'}
    return None
