import time
from collections import Counter
import re, json, secrets, io, zipfile, base64, webbrowser, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from openpyxl import load_workbook, Workbook
from datetime import date, datetime, time as clocktime, timedelta
import math
from openpyxl.xml import DEFUSEDXML

ROOT=Path(__file__).parent
LIMIT=20*1024*1024
TOKEN=secrets.token_urlsafe(32)
def label(p): return '$'+''.join('[]' if k is None else '['+json.dumps(k,ensure_ascii=False)+']' for k in p)
def parse(raw,ext):
    if len(raw)>LIMIT: raise ValueError('Tiedosto on liian suuri (20 Mt).')
    if ext=='.json': return json.loads(raw.decode('utf-8-sig'),parse_constant=lambda x: (_ for _ in ()).throw(ValueError('Virheellinen JSON-luku.')))
    if ext!='.xlsx': raise ValueError('Valitse JSON tai XLSX.')
    if not DEFUSEDXML: raise ValueError('Asenna defusedxml.')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if sum(i.file_size for i in z.infolist())>100*1024*1024 or len(z.infolist())>5000: raise ValueError('Excel-tiedosto on liian suuri purettuna.')
    return load_workbook(io.BytesIO(raw),keep_links=False)
def leaves(data,ext):
    if ext=='.json':
        def walk(v,p=()):
            if isinstance(v,dict):
                for k,x in v.items(): yield from walk(x,p+(k,))
            elif isinstance(v,list):
                for x in v: yield from walk(x,p+(None,))
            else: yield label(p),v
        yield from walk(data)
    else:
        for ws in data.worksheets:
            for c in ws[1]:
                if c.value is not None: yield str(c.value),None
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    if c.data_type!='f' and c.value is not None: yield str(ws.cell(1,c.column).value),c.value

def process(data, ext, fields, mapping, restore, digits):
    reverse = {}
    for k, t in mapping.items():
        pair = json.loads(k)
        if not isinstance(pair, list) or len(pair) not in (2, 3) or not isinstance(pair[0], str) or not isinstance(t, str) or t in reverse:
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
        if method == 'remove': return removed
        if method == 'empty': return ''
        if method == 'fixed': return rule['value']
        text = str(v)
        return text[:1] + '*' * max(1, len(text)-1) if text else ''
    # Reserve irreversible outputs so they cannot accidentally restore as tokens.
    if not restore:
        for path, v in leaves(data, ext):
            rule = fields.get(path)
            if v is not None and rule and rule['method'] in ('mask','fixed','empty','remove'):
                value = irreversible(v, rule)
                if isinstance(value, str):
                    if value in reverse: raise ValueError('Korvausarvo osuu palautustunnisteeseen.')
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
        if not rule or rule['method'] == 'keep': return v
        method = rule['method']
        if v is None and method != 'remove': return v
        if method not in ('random','sequence'):
            result = irreversible(v, rule)
            if result is removed or result != v: counts[method] += 1
            return result
        if not isinstance(v, (str,int,float,bool)):
            raise ValueError('Valittu kenttä sisältää tukemattoman tietotyypin.')
        prefix = rule['value']
        k = json.dumps([prefix,v] if method == 'random' else [prefix,v,'sequence'], ensure_ascii=False)
        if k not in mapping:
            for _ in range(10000):
                if method == 'sequence':
                    sequences[prefix] += 1
                    n = sequences[prefix]
                    if n >= 10**digits: raise ValueError('Juoksevat tunnisteet loppuivat.')
                else: n = secrets.randbelow(10**digits)
                t = prefix + str(n).zfill(digits)
                if t not in reverse and t not in occupied: break
            else: raise ValueError('Tunnisteet loppuivat. Valitse pidempi numerosarja.')
            mapping[k] = t
            reverse[t] = v
            created += 1
        else: reused += 1
        used.add(mapping[k])
        counts[method] += 1
        return mapping[k]
    if ext == '.json':
        def walk(v, p=()):
            if isinstance(v, dict):
                return {k:y for k,x in v.items() if (y:=walk(x,p+(k,))) is not removed}
            if isinstance(v, list):
                return [y for x in v if (y:=walk(x,p+(None,))) is not removed]
            return change(v,label(p))
        records = len(data) if isinstance(data,list) else 1
        raw = json.dumps(walk(data),ensure_ascii=False,indent=2).encode()
    else:
        records = sum(max(0,ws.max_row-1) for ws in data.worksheets)
        for ws in data.worksheets:
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    if c.data_type == 'f' or c.value is None: continue
                    path = str(ws.cell(1,c.column).value)
                    if restore or path in fields:
                        value = change(c.value,path)
                        c.value = None if value is removed or value == '' else value
                        if isinstance(c.value,str): c.data_type = 's'
        out = io.BytesIO(); data.save(out); raw = out.getvalue(); data.close()
    report = {'records':records,'changed':sum(counts.values()),'unique_tokens':len(used),'new_tokens':created,'reused_tokens':reused,'methods':dict(counts),'errors':0,'format':ext,'operation':'restore' if restore else 'mask'}
    return raw, report

def suggest(path, values):
    name=re.sub(r'[^a-z0-9]', '', path.lower().translate(str.maketrans('äöå','aoa')))
    rules=[(('etunimi','firstname','givenname'),'Nimi'),(('sukunimi','lastname','surname','familyname'),'Sukunimi'),(('email','sahkoposti','sposti'),'Sposti'),(('hetu','henkilotunnus','personalidentitycode'),'Hetu'),(('puhelin','phone','mobile'),'Puhelin'),(('opiskelijanumero','studentid','studentnumber'),'Opiskelija'),(('henkilostonumero','employeeid'),'Henkilo'),(('osoite','address'),'Osoite'),(('kaupunki','city','postinumero','postalcode'),'Sijainti'),(('syntymaaika','birthdate','dateofbirth'),'Syntyma'),(('nimi','fullname','name'),'Nimi')]
    for names,prefix in rules:
        if any(name.endswith(n) for n in names): return {'prefix':prefix,'reason':'Kentän nimi'}
    for v in values:
        if not isinstance(v,str): continue
        if re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',v): return {'prefix':'Sposti','reason':'Sähköpostin muoto'}
        if re.fullmatch(r'\d{6}[+\-ABCDEFYXWVU]\d{3}[0-9A-Z]',v): return {'prefix':'Hetu','reason':'Henkilötunnuksen muoto (ei tarkistettu)'}
        if re.fullmatch(r'(?:\+358|0)[0-9 ()-]{6,15}',v): return {'prefix':'Puhelin','reason':'Mahdollinen puhelinnumero'}
    return None

def sample(data,ext):
    if ext=='.json':
        return data[:10] if isinstance(data,list) else data
    return {ws.title:[[c.value for c in row] for row in ws.iter_rows(max_row=min(ws.max_row,11),max_col=min(ws.max_column,50))] for ws in data.worksheets[:5]}

def display_sample(data,ext):
    text=json.dumps(sample(data,ext),ensure_ascii=False,indent=2,default=str)
    return text[:30000]+('\n… (esikatselu rajattu)' if len(text)>30000 else '')

def convert(data, ext):
    if ext == '.json':
        rows = data if isinstance(data, list) else [data]
        if not all(isinstance(row, dict) for row in rows):
            rows = [{'arvo': row} for row in rows]
        headers = list(dict.fromkeys(k for row in rows for k in row))
        if len(headers) > 16384 or len(rows) > 1048575 or len(headers)*len(rows) > 1000000:
            raise ValueError('Aineisto ylittaa muunnoksen taulukkorajat.')
        wb = Workbook(); ws = wb.active; ws.title = 'Data'
        def put(r, c, value):
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False, allow_nan=False)
            if isinstance(value, int) and not isinstance(value, bool) and abs(value) >= 10**15:
                value = str(value)
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError('Luku ei ole kelvollinen Excel-arvo.')
            if isinstance(value, str) and len(value) > 32767:
                raise ValueError('Excel-solun tekstiraja (32767) ylittyy.')
            cell = ws.cell(r,c,value)
            if isinstance(value,str): cell.data_type = 's'
        for c,k in enumerate(headers,1): put(1,c,k)
        for r,row in enumerate(rows,2):
            for c,k in enumerate(headers,1): put(r,c,row.get(k))
        out=io.BytesIO(); wb.save(out); wb.close()
        return out.getvalue(), '.xlsx', len(rows)
    result={}; count=0
    try:
        for ws in data.worksheets:
            if ws.max_row * ws.max_column > 1000000:
                raise ValueError('Excel-valilehti ylittaa miljoonan solun rajan.')
            headers=[]; used=set()
            for i,c in enumerate(ws[1],1):
                base=str(c.value) if c.value is not None else f'Sarake_{i}'
                name=base; n=2
                while name in used: name=f'{base}_{n}'; n+=1
                used.add(name); headers.append(name)
            rows=[]
            for row in ws.iter_rows(min_row=2):
                if all(c.value is None for c in row): continue
                values={}
                for key,c in zip(headers,row):
                    v=c.value
                    if isinstance(v,(date,datetime,clocktime)): v=v.isoformat()
                    elif isinstance(v,timedelta): v=str(v)
                    values[key]=v
                rows.append(values)
            result[ws.title]=rows; count+=len(rows)
    finally: data.close()
    return json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False).encode(), '.json', count

def handle(req):
    ext=req['ext'];data=parse(base64.b64decode(req['data'],validate=True),ext)
    if req['action']=='convert':
        raw, target, count = convert(data, ext)
        if len(raw)>LIMIT: raise ValueError('Tulostiedosto ylittaa 20 Mt rajan.')
        return {'data':base64.b64encode(raw).decode(),'ext':target,'count':count}
    if req['action']=='inspect':
        samples={}
        for p,v in leaves(data,ext):
            bucket=samples.setdefault(p,[])
            if v is not None and len(bucket)<100: bucket.append(v)
        fields=sorted(samples)
        suggestions={p:r for p in fields if (r:=suggest(p,samples[p]))}
        if ext=='.xlsx':data.close()
        return {'fields':fields,'suggestions':suggestions}
    restore=req['action']=='restore'; fields=req.get('fields',{}); digits=int(req.get('digits',12)); mapping=req.get('mapping',{})
    if not isinstance(mapping,dict): raise ValueError('Virheellinen palautustiedosto.')
    if not restore:
        if not isinstance(fields,dict) or not fields or digits not in (6,8,12,16): raise ValueError('Valitse kentät ja numerosarjan pituus.')
        fields={k:({'method':'random','value':v} if isinstance(v,str) else v) for k,v in fields.items()}
        for rule in fields.values():
            if not isinstance(rule,dict) or rule.get('method') not in ('random','sequence','mask','fixed','remove','empty','keep') or not isinstance(rule.get('value'),str): raise ValueError('Virheellinen käsittelysääntö.')
            v=rule['value']
            if rule['method'] in ('random','sequence') and (not v or len(v)>64 or not v[0].isalpha() or not all(c.isalnum() or c=='_' for c in v)): raise ValueError('Virheellinen tunnistesana.')
            if rule['method']=='fixed' and len(v)>32767: raise ValueError('Vakioarvo liian pitkä.')
    before=display_sample(data,ext) if req['action']=='preview' else None
    started=time.perf_counter()
    raw,report=process(data,ext,fields,mapping,restore,digits)
    report['seconds']=round(time.perf_counter()-started,4)
    result={'data':base64.b64encode(raw).decode(),'mapping':mapping if not restore else None,'count':report['changed'],'report':report}
    if before is not None:
        parsed=parse(raw,ext)
        result.update(before=before,after=display_sample(parsed,ext))
        if ext=='.xlsx': parsed.close()
    return result

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,body,typ,status=200):
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'");self.end_headers();self.wfile.write(body)
    def valid(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
    def do_GET(self):
        if not self.valid():return self.send(b'Forbidden','text/plain',403)
        files={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css'),'/app.js':('app.js','application/javascript')}
        if self.path not in files:return self.send(b'Not found','text/plain',404)
        name,typ=files[self.path];raw=(ROOT/'static'/name).read_bytes().replace(b'__TOKEN__',TOKEN.encode());self.send(raw,typ)
    def do_POST(self):
        if not self.valid() or self.path!='/api' or self.headers.get('X-DataMask-Token')!=TOKEN or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}':return self.send(b'Forbidden','text/plain',403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<60*1024*1024:raise ValueError('Pyyntö liian suuri.')
            result=handle(json.loads(self.rfile.read(n)));status=200
        except Exception as e:result={'error':str(e) if isinstance(e,ValueError) else 'Tiedoston käsittely epäonnistui.'};status=400
        self.send(json.dumps(result,ensure_ascii=False).encode(),'application/json; charset=utf-8',status)
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);url=f'http://127.0.0.1:{server.server_port}/';print('DataMask:',url,'\nSulje palvelin Ctrl+C.');threading.Timer(.5,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
