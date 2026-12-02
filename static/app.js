'use strict';
const q = s => document.querySelector(s), media = matchMedia('(prefers-color-scheme: dark)');
let mode = 'mask', file = null, encoded = null, fields = [], busy = false, urls = [];
function theme() {
    let t = q('#theme').value;
    document.documentElement.dataset.theme = t === 'auto' ? (media.matches ? 'dark' : 'light') : t;
    try {
        localStorage.setItem('datamask-theme', t);
    }
    catch { }
}
try {
    q('#theme').value = localStorage.getItem('datamask-theme') || 'auto';
}
catch {
    q('#theme').value = 'auto';
}
if (!q('#theme').value)
    q('#theme').value = 'auto';
q('#theme').onchange = theme;
media.addEventListener('change', theme);
theme();
const status = t => q('#status').textContent = t;
const ext = () => file.name.toLowerCase().endsWith('.xlsx') ? '.xlsx' : '.json';
function clearLinks() {
    urls.forEach(URL.revokeObjectURL);
    urls = [];
    q('#downloads').replaceChildren();
}
function lock(v) {
    busy = v;
    document.querySelectorAll('button,input,select').forEach(e => e.disabled = v);
    if (!v)
        render();
}
function example(f) {
    return f.prefix + '1234567890123456'.slice(0, +q('#digits').value);
}
function render() {
    q('#rows').replaceChildren();
    for (const f of fields) {
        if (!f.name.toLowerCase().includes(q('#search').value.toLowerCase()))
            continue;
        let tr = document.createElement('tr'), cells = Array.from({ length: 5 }, () => tr.appendChild(document.createElement('td'))), c = document.createElement('input'), p = document.createElement('input');
        c.type = 'checkbox';
        c.checked = f.on;
        c.setAttribute('aria-label', f.name);
        p.type = 'text';
        p.value = f.prefix;
        p.disabled = !f.on || busy;
        p.setAttribute('aria-label', 'Tunnistesana ' + f.name);
        cells[0].append(c);
        cells[1].textContent = f.name;
        cells[2].textContent = f.suggestion?.reason || 'Ei ehdotusta';
        cells[3].append(p);
        cells[4].textContent = f.on ? example(f) : 'Ei muuteta';
        c.onchange = () => {
            f.on = c.checked;
            render();
        };
        p.oninput = () => {
            f.prefix = p.value;
            cells[4].textContent = example(f);
            preview();
        };
        q('#rows').append(tr);
    }
    q('#count').textContent = fields.filter(f => f.on).length + ' / ' + fields.length + ' valittu';
    preview();
}
let cached = null;
function preview() {
    cached = null;
    q('#preview').hidden = true;
    q('#before').textContent = '';
    q('#after').textContent = '';
}
async function api(action, extra = {}) {
    let r = await fetch('/api', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-DataMask-Token': q('meta[name=token]').content }, body: JSON.stringify({ action, ext: ext(), data: encoded, ...extra }) });
    let j = await r.json();
    if (!r.ok)
        throw Error(j.error || 'Käsittely epäonnistui');
    return j;
}
function read(f) {
    return new Promise((resolve, reject) => {
        let r = new FileReader();
        r.onload = () => resolve(r.result.split(',')[1]);
        r.onerror = reject;
        r.readAsDataURL(f);
    });
}
async function load(f) {
    if (!f || busy)
        return;
    clearLinks();
    file = null;
    encoded = null;
    fields = [];
    q('#filename').textContent = '';
    lock(true);
    try {
        if (!/\.(json|xlsx)$/i.test(f.name) || f.size > 20 * 1024 * 1024)
            throw Error('Valitse enintään 20 Mt JSON tai XLSX.');
        file = f;
        encoded = await read(f);
        if (mode === 'mask') {
            let j = await api('inspect');
            fields = j.fields.map(name => ({ name, prefix: j.suggestions[name]?.prefix || 'Data', suggestion: j.suggestions[name], on: false }));
        }
        q('#filename').textContent = f.name;
        q('#output').value = f.name.replace(/\.[^.]+$/, '') + (mode === 'mask' ? '_random' : '_palautettu') + ext();
        status('Aineisto valittu.');
    }
    catch (e) {
        file = null;
        encoded = null;
        status(e.message);
    }
    finally {
        lock(false);
    }
}
function nav(m) {
    if (busy)
        return;
    mode = m;
    file = null;
    encoded = null;
    fields = [];
    clearLinks();
    q('#source').value = '';
    q('#key').value = '';
    q('#filename').textContent = '';
    q('#output').value = '';
    q('#fields').hidden = m === 'restore';
    q('#prev').hidden = m === 'restore';
    q('#preview').hidden = true;
    q('#heading').textContent = m === 'mask' ? 'Satunnaista aineisto' : 'Palauta alkuperäinen data';
    q('#keylabel').textContent = m === 'mask' ? 'Olemassa oleva palautustiedosto (valinnainen)' : 'Palautustiedosto (pakollinen)';
    q('#run').textContent = m === 'mask' ? 'Satunnaista ja tallenna' : 'Palauta ja tallenna';
    for (const x of ['mask', 'restore'])
        q('#' + x).classList.toggle('active', x === m);
    render();
    status('Valitse aineisto.');
}
q('#mask').onclick = () => nav('mask');
q('#restore').onclick = () => nav('restore');
q('#source').onchange = e => load(e.target.files[0]);
q('#drop').ondragover = e => e.preventDefault();
q('#drop').ondrop = e => {
    e.preventDefault();
    load(e.dataTransfer.files[0]);
};
q('#all').onclick = () => {
    fields.forEach(f => f.on = true);
    render();
};
q('#none').onclick = () => {
    fields.forEach(f => f.on = false);
    render();
};
q('#search').oninput = render;
q('#digits').onchange = render;
q('#suggest').onclick = () => {
    fields.forEach(f => {
        if (f.suggestion) {
            f.on = true;
            f.prefix = f.suggestion.prefix;
        }
    });
    render();
};
q('#key').onchange = preview;
async function options() {
    let k = q('#key').files[0], mapping = {};
    if (k) {
        if (k.size > 20 * 1024 * 1024)
            throw Error('Palautustiedosto liian suuri.');
        mapping = JSON.parse(await k.text());
    }
    return { mapping, fields: Object.fromEntries(fields.filter(f => f.on).map(f => [f.name, f.prefix.trim()])), digits: +q('#digits').value };
}
q('#prev').onclick = async () => {
    if (busy || !file)
        return status('Valitse aineisto ensin.');
    lock(true);
    try {
        let opts = await options(), j = await api('preview', opts);
        lock(false);
        cached = { signature: JSON.stringify(opts), result: j };
        q('#before').textContent = j.before;
        q('#after').textContent = j.after;
        q('#preview').hidden = false;
        q('#preview').scrollIntoView({ block: 'nearest' });
        status('Esikatselu valmis: ' + j.count + ' arvoa käsitelty.');
    }
    catch (e) {
        lock(false);
        status(e.message);
    }
};
function link(blob, name, text) {
    let u = URL.createObjectURL(blob);
    urls.push(u);
    let a = document.createElement('a');
    a.href = u;
    a.download = name;
    a.textContent = text;
    q('#downloads').append(a);
}
q('#run').onclick = async () => {
    if (busy)
        return;
    if (!file)
        return status('Valitse aineisto ensin.');
    clearLinks();
    lock(true);
    try {
        let k = q('#key').files[0], mapping = {};
        if (mode === 'restore' && !k)
            throw Error('Valitse palautustiedosto.');
        if (k) {
            if (k.size > 20 * 1024 * 1024)
                throw Error('Palautustiedosto liian suuri.');
            mapping = JSON.parse(await k.text());
        }
        if (mode === 'mask' && !confirm('Palautustiedosto sisältää alkuperäiset tiedot salaamattomina. Jatketaanko?'))
            return;
        let opts = { mapping, fields: Object.fromEntries(fields.filter(f => f.on).map(f => [f.name, f.prefix.trim()])), digits: +q('#digits').value };
        let j = mode === 'mask' && cached?.signature === JSON.stringify(opts) ? cached.result : await api(mode, opts);
        let name = q('#output').value.trim();
        if (!name.toLowerCase().endsWith(ext()))
            name += ext();
        link(new Blob([Uint8Array.from(atob(j.data), c => c.charCodeAt(0))]), name, 'Lataa tulostiedosto');
        if (mode === 'mask')
            link(new Blob([JSON.stringify(j.mapping, null, 2)], { type: 'application/json' }), 'palautus.json', 'Lataa palautustiedosto');
        status('Valmis: ' + j.count + ' arvoa käsitelty. Lataa tiedostot yllä olevista linkeistä.');
        q('#downloads').scrollIntoView({ block: 'nearest' });
    }
    catch (e) {
        status(e.message);
    }
    finally {
        lock(false);
    }
};
render();
