import io
import json
import secrets
from collections import Counter
from handlers.files import label, leaves

def process(data, ext, fields, mapping, restore, digits):
    reverse = {}
    for k, t in mapping.items():
        pair = json.loads(k)
        if not isinstance(pair, list) or len(pair) not in (2, 3) or (not isinstance(pair[0], str)) or (not isinstance(t, str)) or (t in reverse):
            raise ValueError('Virheellinen palautustiedosto.')
        reverse[t] = pair[1]
    occupied = {v for _, v in leaves(data, ext) if isinstance(v, str)}
    if not restore and occupied.intersection(reverse):
        raise ValueError('Aineistossa on jo palautustiedoston tunnisteita.')
    counts = Counter()
    used = set()
    created = reused = 0
    sequences = Counter()
    removed = object()

    def irreversible(v, rule):
        method = rule['method']
        if method == 'remove':
            return removed
        if method == 'empty':
            return ''
        if method == 'fixed':
            return rule['value']
        text = str(v)
        return text[:1] + '*' * max(1, len(text) - 1) if text else ''
    # Reserve irreversible outputs to avoid accidental restoration.
    if not restore:
        for path, v in leaves(data, ext):
            rule = fields.get(path)
            if v is not None and rule and (rule['method'] in ('mask', 'fixed', 'empty', 'remove')):
                value = irreversible(v, rule)
                if isinstance(value, str):
                    if value in reverse:
                        raise ValueError('Korvausarvo osuu palautustunnisteeseen.')
                    occupied.add(value)

    def change(v, path):
        nonlocal created, reused
        if restore:
            if isinstance(v, str) and v in reverse:
                counts['restore'] += 1
                used.add(v)
                return reverse[v]
            return v
        rule = fields.get(path)
        if not rule or rule['method'] == 'keep':
            return v
        method = rule['method']
        if v is None and method != 'remove':
            return v
        if method not in ('random', 'sequence'):
            result = irreversible(v, rule)
            if result is removed or result != v:
                counts[method] += 1
            return result
        if not isinstance(v, (str, int, float, bool)):
            raise ValueError('Valittu kenttä sisältää tukemattoman tietotyypin.')
        prefix = rule['value']
        k = json.dumps([prefix, v] if method == 'random' else [prefix, v, 'sequence'], ensure_ascii=False)
        if k not in mapping:
            for _ in range(10000):
                if method == 'sequence':
                    sequences[prefix] += 1
                    n = sequences[prefix]
                    if n >= 10 ** digits:
                        raise ValueError('Juoksevat tunnisteet loppuivat.')
                else:
                    n = secrets.randbelow(10 ** digits)
                t = prefix + str(n).zfill(digits)
                if t not in reverse and t not in occupied:
                    break
            else:
                raise ValueError('Tunnisteet loppuivat. Valitse pidempi numerosarja.')
            mapping[k] = t
            reverse[t] = v
            created += 1
        else:
            reused += 1
        used.add(mapping[k])
        counts[method] += 1
        return mapping[k]
    if ext == '.json':

        def walk(v, p=()):
            if isinstance(v, dict):
                return {k: y for k, x in v.items() if (y := walk(x, p + (k,))) is not removed}
            if isinstance(v, list):
                return [y for x in v if (y := walk(x, p + (None,))) is not removed]
            return change(v, label(p))
        records = len(data) if isinstance(data, list) else 1
        raw = json.dumps(walk(data), ensure_ascii=False, indent=2).encode()
    else:
        records = sum((max(0, ws.max_row - 1) for ws in data.worksheets))
        for ws in data.worksheets:
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    if c.data_type == 'f' or c.value is None:
                        continue
                    path = str(ws.cell(1, c.column).value)
                    if restore or path in fields:
                        value = change(c.value, path)
                        c.value = None if value is removed or value == '' else value
                        if isinstance(c.value, str):
                            c.data_type = 's'
        out = io.BytesIO()
        data.save(out)
        raw = out.getvalue()
        data.close()
    report = {'records': records, 'changed': sum(counts.values()), 'unique_tokens': len(used), 'new_tokens': created, 'reused_tokens': reused, 'methods': dict(counts), 'errors': 0, 'format': ext, 'operation': 'restore' if restore else 'mask'}
    return (raw, report)
