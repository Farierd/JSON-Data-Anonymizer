import base64
import time
from handlers.files import LIMIT, parse, leaves
from core.pseudonymization import process
from core.detection import suggest, load_rules, save_rules, PROFILES
from core.preview import display_sample
from core.conversion import convert

def handle(req):
    if not isinstance(req, dict) or req.get('action') not in ('inspect', 'convert', 'mask', 'restore', 'preview', 'detection_get', 'detection_save'):
        raise ValueError('Tuntematon toiminto.')
    if req['action'] == 'detection_get':
        return load_rules()
    if req['action'] == 'detection_save':
        return save_rules(req.get('config'))
    ext = req['ext']
    data = parse(base64.b64decode(req['data'], validate=True), ext)
    if req['action'] == 'convert':
        raw, target, count = convert(data, ext)
        if len(raw) > LIMIT:
            raise ValueError('Tulostiedosto ylittaa 20 Mt rajan.')
        return {'data': base64.b64encode(raw).decode(), 'ext': target, 'count': count}
    if req['action'] == 'inspect':
        samples = {}
        for p, v in leaves(data, ext):
            bucket = samples.setdefault(p, [])
            if v is not None and len(bucket) < 100:
                bucket.append(v)
        fields = sorted(samples)
        profile = req.get('detection_profile', 'all')
        if profile not in PROFILES:
            raise ValueError('Tuntematon tunnistusprofiili.')
        config = load_rules()
        suggestions = {p: r for p in fields if (r := suggest(p, samples[p], profile, config))}
        if ext == '.xlsx':
            data.close()
        return {'fields': fields, 'suggestions': suggestions}
    restore = req['action'] == 'restore'
    fields = req.get('fields', {})
    digits = int(req.get('digits', 12))
    mapping = req.get('mapping', {})
    if not isinstance(mapping, dict):
        raise ValueError('Virheellinen palautustiedosto.')
    if not restore:
        if not isinstance(fields, dict) or not fields or digits not in (6, 8, 12, 16):
            raise ValueError('Valitse kentät ja numerosarjan pituus.')
        fields = {k: {'method': 'random', 'value': v} if isinstance(v, str) else v for k, v in fields.items()}
        for rule in fields.values():
            if not isinstance(rule, dict) or rule.get('method') not in ('random', 'sequence', 'mask', 'fixed', 'remove', 'empty', 'keep', 'partial') or (not isinstance(rule.get('value'), str)):
                raise ValueError('Virheellinen käsittelysääntö.')
            v = rule['value']
            if rule['method'] in ('random', 'sequence', 'partial') and (not v or len(v) > 64 or (not v[0].isalpha()) or (not all((c.isalnum() or c == '_' for c in v)))):
                raise ValueError('Virheellinen tunnistesana.')
            if rule['method'] == 'partial':
                separator = rule.get('separator')
                if not isinstance(separator, str) or not separator or len(separator) > 128 or rule.get('part') not in ('first', 'last') or rule.get('occurrence') not in ('first', 'last'):
                    raise ValueError('Virheellinen osittaisen pseudonymisoinnin asetus.')
            if rule['method'] == 'fixed' and len(v) > 32767:
                raise ValueError('Vakioarvo liian pitkä.')
    before = display_sample(data, ext) if req['action'] == 'preview' else None
    started = time.perf_counter()
    raw, report = process(data, ext, fields, mapping, restore, digits)
    report['seconds'] = round(time.perf_counter() - started, 4)
    result = {'data': base64.b64encode(raw).decode(), 'mapping': mapping if not restore else None, 'count': report['changed'], 'report': report}
    if before is not None:
        parsed = parse(raw, ext)
        result.update(before=before, after=display_sample(parsed, ext))
        if ext == '.xlsx':
            parsed.close()
    return result
