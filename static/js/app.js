'use strict';
const q = s => document.querySelector(s), media = matchMedia('(prefers-color-scheme: dark)');
let page = 'mask', reportReady = false;
let mode = 'mask', file = null, encoded = null, fields = [], busy = false, urls = [];
const status = t => q('#status').textContent = t;
const ext = () => file.name.toLowerCase().endsWith('.xlsx') ? '.xlsx' : '.json';
function clearLinks() {
    reportReady = false;
    urls.forEach(URL.revokeObjectURL);
    urls = [];
    q('#downloads').replaceChildren();
    q('#report').hidden = true;
}
function lock(v) {
    busy = v;
    document.querySelectorAll('button,input,select').forEach(e => e.disabled = v);
    if (!v)
        render();
}
function example(f) {
    return ({ partial: 'Osittainen tunniste – katso esikatselu', mask: 'M****', fixed: f.prefix, remove: 'Poistetaan', empty: 'Tyhjä', keep: 'Ei muuteta', sequence: f.prefix + '1'.padStart(+q('#digits').value, '0'), random: f.prefix + '1234567890123456'.slice(0, +q('#digits').value) })[f.method];
}
const expandedFields = new WeakSet();
function render() {
    const list = q('#rows');
    list.replaceChildren();
    for (const f of fields) {
        if (!f.name.toLowerCase().includes(q('#search').value.toLowerCase())) continue;
        const card = document.createElement('article');
        card.className = 'field-card';
        const head = document.createElement('div');
        head.className = 'field-head';
        const c = document.createElement('input');
        c.type = 'checkbox'; c.checked = f.on; c.disabled = busy;
        c.setAttribute('aria-label', f.name);
        const info = document.createElement('div');
        const name = document.createElement('strong'); name.textContent = f.name;
        const hint = document.createElement('small');
        hint.textContent = f.suggestion?.reason || 'Ei ehdotusta';
        info.append(name, hint);
        const toggle = document.createElement('button');
        const open = expandedFields.has(f);
        toggle.textContent = open ? 'Sulje asetukset' : 'Asetukset';
        toggle.setAttribute('aria-expanded', String(open));
        toggle.disabled = busy;
        toggle.onclick = () => { if (open) expandedFields.delete(f); else expandedFields.add(f); render(); };
        head.append(c, info, toggle); card.append(head);
        const body = document.createElement('div'); body.className = 'field-settings'; body.hidden = !open;
        function control(title, el) {
            const label = document.createElement('label');
            label.textContent = title; label.append(el); body.append(label);
        }
        const method = document.createElement('select');
        for (const [value, label] of Object.entries({ random: 'Satunnainen (palautettava)', sequence: 'Juokseva (palautettava)', partial: 'Osittainen pseudonymisointi', mask: 'Peitä (ei palautusta)', fixed: 'Vakioarvo (ei palautusta)', remove: 'Poista (ei palautusta)', empty: 'Tyhjennä (ei palautusta)', keep: 'Säilytä' })) method.add(new Option(label, value));
        method.value = f.method; method.disabled = !f.on || busy;
        method.onchange = () => { f.method = method.value; render(); };
        control('Käsittelymenetelmä', method);
        const p = document.createElement('input'); p.type = 'text'; p.value = f.prefix;
        p.disabled = !f.on || busy;
        if (['random','sequence','fixed','partial'].includes(f.method)) control(f.method === 'fixed' ? 'Vakioarvo' : 'Tunnistesana', p);
        if (f.method === 'partial') {
            const separator = document.createElement('input'); separator.type = 'text';
            separator.value = f.separator ?? ' - '; separator.disabled = !f.on || busy;
            separator.oninput = () => { f.separator = separator.value; preview(); };
            control('Erotin', separator);
            for (const [key, title, labels] of [['part','Käsiteltävä osa',['Ennen erotinta','Erottimen jälkeen']],['occurrence','Erottimen sijainti',['Ensimmäinen erotin','Viimeinen erotin']]]) {
                const select = document.createElement('select');
                select.add(new Option(labels[0], 'first')); select.add(new Option(labels[1], 'last'));
                select.value = f[key] ?? 'first'; select.disabled = !f.on || busy;
                select.onchange = () => { f[key] = select.value; preview(); };
                control(title, select);
            }
        }
        const sample = document.createElement('div'); sample.className = 'field-example';
        const updateSample = () => { sample.textContent = f.on ? method.selectedOptions[0].textContent + ' · ' + example(f) : 'Ei muuteta'; };
        updateSample();
        p.oninput = () => { f.prefix = p.value; updateSample(); preview(); };
        c.onchange = () => { f.on = c.checked; if (f.on) expandedFields.add(f); render(); };
        card.append(body, sample); list.append(card);
    }
    if (!list.children.length) { const empty = document.createElement('p'); empty.className = 'empty-state'; empty.textContent = fields.length ? 'Hakua vastaavia kenttiä ei löytynyt.' : 'Valitse aineisto nähdäksesi kentät.'; list.append(empty); }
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
    let r = await fetch('/api', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-DataMask-Token': q('meta[name=token]').content }, body: JSON.stringify({ action, ext: file ? ext() : null, data: encoded, ...extra }) });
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
            let j = await api('inspect', { detection_profile: q('#detectionProfile').value });
            fields = j.fields.map(name => ({ name, prefix: j.suggestions[name]?.prefix || 'Data', suggestion: j.suggestions[name], on: false, method: 'random' }));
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
    if (m === mode) {
        showPage(m);
        return;
    }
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
    showPage(m);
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
            f.method = 'random';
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
    return { mapping, fields: Object.fromEntries(fields.filter(f => f.on).map(f => [f.name, { method: f.method, value: f.method === 'fixed' ? f.prefix : f.prefix.trim(), separator: f.separator ?? ' - ', part: f.part ?? 'first', occurrence: f.occurrence ?? 'first' }])), digits: +q('#digits').value };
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
        if (mode === 'mask' && fields.some(f => f.on && ['mask', 'fixed', 'remove', 'empty'].includes(f.method)) && !confirm('Valitut peruuttamattomat menetelmät eivät ole palautettavissa. Jatketaanko?'))
            return;
        let opts = { mapping, fields: Object.fromEntries(fields.filter(f => f.on).map(f => [f.name, { method: f.method, value: f.method === 'fixed' ? f.prefix : f.prefix.trim(), separator: f.separator ?? ' - ', part: f.part ?? 'first', occurrence: f.occurrence ?? 'first' }])), digits: +q('#digits').value };
        let j = mode === 'mask' && cached?.signature === JSON.stringify(opts) ? cached.result : await api(mode, opts);
        let name = q('#output').value.trim();
        if (!name.toLowerCase().endsWith(ext()))
            name += ext();
        link(new Blob([Uint8Array.from(atob(j.data), c => c.charCodeAt(0))]), name, 'Lataa tulostiedosto');
        if (mode === 'mask')
            link(new Blob([JSON.stringify(j.mapping, null, 2)], { type: 'application/json' }), 'palautus.json', 'Lataa palautustiedosto');
        const report = j.report;
        const labels = { records: 'Tietueita / Excel-rivejä', changed: 'Käsiteltyjä arvoja', unique_tokens: 'Yksilöllisiä tunnisteita', new_tokens: 'Uusia tunnisteita', reused_tokens: 'Uudelleen käytettyjä tunnisteita', errors: 'Virheitä', seconds: 'Käsittelyaika (s)' };
        q('#reportrows').replaceChildren();
        for (const [key, label] of Object.entries(labels)) {
            const dt = document.createElement('dt'), dd = document.createElement('dd');
            dt.textContent = label;
            dd.textContent = report[key];
            q('#reportrows').append(dt, dd);
        }
        q('#methodreport').textContent = Object.entries(report.methods).map(([k, v]) => ({ partial: 'Osittainen pseudonymisointi', random: 'Satunnainen', sequence: 'Juokseva', mask: 'Peitetty', fixed: 'Vakioarvo', remove: 'Poistettu', empty: 'Tyhjennetty', restore: 'Palautettu' }[k] || k) + ': ' + v).join(' · ');
        reportReady = true;
        q('#report').hidden = false;
        link(new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' }), 'kasittelyraportti.json', 'Lataa käsittelyraportti');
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
