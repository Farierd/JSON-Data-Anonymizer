import subprocess, sys, json, html, xml.etree.ElementTree as ET
from pathlib import Path
root = Path(__file__).resolve().parents[1]
reports = root / 'reports'
reports.mkdir(exist_ok=True)
p = subprocess.run([sys.executable, '-m', 'pytest', '--cov=core', '--cov=handlers', '--cov=server', '--cov-report=html:reports/coverage_html', '--cov-report=json:reports/coverage.json', '--junitxml=reports/results.xml', '-q'], cwd=root)
if not (reports / 'results.xml').exists():
    sys.exit(p.returncode)
suite = ET.parse(reports / 'results.xml').getroot().find('testsuite')
cases = list(suite.iter('testcase'))
total = len(cases)
fail = sum((c.find('failure') is not None or c.find('error') is not None for c in cases))
skip = sum((c.find('skipped') is not None for c in cases))
passed = total - fail - skip
cov = json.loads((reports / 'coverage.json').read_text())['totals']['percent_covered']
rows = []
for c in cases:
    f = c.find('failure')
    e = c.find('error')
    s = c.find('skipped')
    issue = f if f is not None else e if e is not None else s
    status = 'Hylatty' if f is not None or e is not None else 'Ohitettu' if s is not None else 'Lapaisty'
    rows.append(f'''<tr><td>{html.escape(c.get('name'))}</td><td class="{status}">{status}</td><td>{float(c.get('time', 0)):.3f} s</td><td>{(html.escape(issue.get('message', '')) if issue is not None else '')}</td></tr>''')
page = f"""<!doctype html><html lang="fi"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>DataMask testiraportti</title><style>body{{font:16px system-ui;background:#0f0f10;color:#e5e7eb;max-width:1100px;margin:40px auto;padding:20px}}header,section{{background:#1c1c1e;padding:24px;border-radius:12px;margin:16px 0}}h1{{margin:0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}}.metric{{background:#27272a;padding:20px;border-radius:8px}}strong{{display:block;font-size:32px}}.Lapaisty{{color:#22c55e}}.Hylatty{{color:#fca5a5}}table{{width:100%;border-collapse:collapse;font-size:14px}}td,th{{text-align:left;padding:10px;border-bottom:1px solid #38383d;overflow-wrap:anywhere}}a{{color:#86efac}}.bar{{display:flex;height:14px;border-radius:8px;overflow:hidden}}button{{padding:8px;background:#27272a;color:white;border:1px solid #666;border-radius:5px}}</style><header><small>DATAMASK / LAADUNVARMISTUS</small><h1>Automaattinen testiraportti</h1><p>DataMask v8.2 | Python / pytest</p></header><section><div class="grid"><div class="metric">Testit<strong>{total}</strong></div><div class="metric Lapaisty">Läpäisty<strong>{passed}</strong></div><div class="metric Hylatty">Epäonnistunut<strong>{fail}</strong></div><div class="metric">Rivikattavuus<strong>{cov:.1f}%</strong></div></div><p>Läpäisyaste {passed / total * 100:.1f}% · Ohitettu {skip}</p><div class="bar"><div style="width:{passed / total * 100}%;background:#22c55e"></div><div style="width:{fail / total * 100}%;background:#ef4444"></div></div><p><a href="coverage_html/index.html">Avaa yksityiskohtainen kattavuusraportti</a></p></section><section><h2>Testitulokset</h2><button onclick="document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.querySelector('.Hylatty'))">Vain epäonnistuneet</button> <button onclick="document.querySelectorAll('tbody tr').forEach(r=>r.hidden=false)">Kaikki</button><table><thead><tr><th>Testi</th><th>Tulos</th><th>Aika</th><th>Virhe</th></tr></thead><tbody>{''.join(rows)}</tbody></table></section><section><h2>Rajaukset</h2><p>Kolme tunnistustestiä kuvaa tavoiteltuja uusia tunnistussääntöjä. Tuntemattoman toiminnon hylkäys on rajapinnan turvallisuustavoite. Selain-, Windows- ja kattavaa tietoturvatestausta ei tehty.</p></section></html>"""
(reports / 'testiraportti.html').write_text(page, encoding='utf-8')
sys.exit(p.returncode)
