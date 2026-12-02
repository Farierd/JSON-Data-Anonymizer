'use strict';
const q = s => document.querySelector(s), media = matchMedia('(prefers-color-scheme: dark)');
let page = 'mask', reportReady = false;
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
    return ({mask:'M****', fixed:f.prefix, remove:'Poistetaan', empty:'Tyhjä', keep:'Ei muuteta', sequence:f.prefix + '1'.padStart(+q('#digits').value,'0'), random:f.prefix + '1234567890123456'.slice(0,+q('#digits').value)})[f.method];
}
function render() {
    q('#rows').replaceChildren();
    for (const f of fields) {
        if (!f.name.toLowerCase().includes(q('#search').value.toLowerCase()))
            continue;
        let tr = document.createElement('tr'), cells = Array.from({ length: 6 }, () => tr.appendChild(document.createElement('td'))), c = document.createElement('input'), p = document.createElement('input');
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
        const method = document.createElement('select');
        for (const [value, label] of Object.entries({random:'Satunnainen (palautettava)',sequence:'Juokseva (palautettava)',mask:'Peitä (ei palautusta)',fixed:'Vakioarvo (ei palautusta)',remove:'Poista (ei palautusta)',empty:'Tyhjennä (ei palautusta)',keep:'Säilytä'})) {
            method.add(new Option(label,value));
        }
        method.value = f.method;
        method.disabled = !f.on || busy;
        method.setAttribute('aria-label','Menetelmä '+f.name);
        method.onchange = () => { f.method = method.value; render(); };
        cells[3].append(method);
        p.disabled = !f.on || busy || !['random','sequence','fixed'].includes(f.method);
        cells[4].append(p);
        cells[5].textContent = f.on ? example(f) : 'Ei muuteta';
        c.onchange = () => {
            f.on = c.checked;
            render();
        };
        p.oninput = () => {
            f.prefix = p.value;
            cells[5].textContent = example(f);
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
    if (m === mode) { showPage(m); return; }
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
    return { mapping, fields: Object.fromEntries(fields.filter(f => f.on).map(f => [f.name, {method:f.method,value:f.method === 'fixed' ? f.prefix : f.prefix.trim()}])), digits: +q('#digits').value };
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
        if (mode === 'mask' && fields.some(f => f.on && ['mask','fixed','remove','empty'].includes(f.method)) && !confirm('Valitut peruuttamattomat menetelmät eivät ole palautettavissa. Jatketaanko?')) return;
        let opts = { mapping, fields: Object.fromEntries(fields.filter(f => f.on).map(f => [f.name, {method:f.method,value:f.method === 'fixed' ? f.prefix : f.prefix.trim()}])), digits: +q('#digits').value };
        let j = mode === 'mask' && cached?.signature === JSON.stringify(opts) ? cached.result : await api(mode, opts);
        let name = q('#output').value.trim();
        if (!name.toLowerCase().endsWith(ext()))
            name += ext();
        link(new Blob([Uint8Array.from(atob(j.data), c => c.charCodeAt(0))]), name, 'Lataa tulostiedosto');
        if (mode === 'mask')
            link(new Blob([JSON.stringify(j.mapping, null, 2)], { type: 'application/json' }), 'palautus.json', 'Lataa palautustiedosto');
        const report = j.report;
        const labels = {records:'Tietueita / Excel-rivejä',changed:'Käsiteltyjä arvoja',unique_tokens:'Yksilöllisiä tunnisteita',new_tokens:'Uusia tunnisteita',reused_tokens:'Uudelleen käytettyjä tunnisteita',errors:'Virheitä',seconds:'Käsittelyaika (s)'};
        q('#reportrows').replaceChildren();
        for (const [key,label] of Object.entries(labels)) {
            const dt=document.createElement('dt'), dd=document.createElement('dd');
            dt.textContent=label; dd.textContent=report[key]; q('#reportrows').append(dt,dd);
        }
        q('#methodreport').textContent=Object.entries(report.methods).map(([k,v])=>({random:'Satunnainen',sequence:'Juokseva',mask:'Peitetty',fixed:'Vakioarvo',remove:'Poistettu',empty:'Tyhjennetty',restore:'Palautettu'}[k]||k)+': '+v).join(' · ');
        reportReady = true;
        q('#report').hidden=false;
        link(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}),'kasittelyraportti.json','Lataa käsittelyraportti');
        status('Valmis: '  + j.count + ' arvoa käsitelty. Lataa tiedostot yllä olevista linkeistä.');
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

const profileKey = 'datamask-profiles-v1';
const validMethods = new Set(['random','sequence','mask','fixed','remove','empty','keep']);
let profiles = [];
function validateProfiles(data) {
    if (!Array.isArray(data) || data.length > 200) throw Error('Virheellinen profiilitiedosto.');
    const names = new Set();
    return data.map(p => {
        if (!p || typeof p.name !== 'string' || !p.name.trim() || p.name.length > 100 || names.has(p.name) || !['6','8','12','16'].includes(p.digits) || !Array.isArray(p.fields) || p.fields.length > 10000) throw Error('Virheellinen profiili.');
        names.add(p.name);
        const seen = new Set();
        const items = p.fields.map(f => {
            if (!f || typeof f.name !== 'string' || seen.has(f.name) || !validMethods.has(f.method) || typeof f.prefix !== 'string' || typeof f.on !== 'boolean') throw Error('Virheellinen kenttäasetus.');
            seen.add(f.name);
            return {name:f.name,method:f.method,prefix:f.prefix,on:f.on};
        });
        return {name:p.name,digits:p.digits,fields:items};
    });
}
function persist(next) {
    next = validateProfiles(next);
    localStorage.setItem(profileKey, JSON.stringify(next));
    profiles = next;
    renderProfiles();
}
function renderProfiles() {
    const select = q('#quickprofile'), previous = select.value;
    select.replaceChildren(new Option('Valitse profiili',''));
    q('#profilelist').replaceChildren();
    profiles.forEach(p => {
        select.add(new Option(p.name,p.name));
        const row = document.createElement('div'); row.className = 'profile-row';
        const label = document.createElement('span'); label.textContent = p.name + ' · ' + p.fields.filter(f=>f.on).length + ' valittua kenttää';
        const use = document.createElement('button'); use.textContent = 'Käytä'; use.onclick = () => applyProfile(p.name);
        const del = document.createElement('button'); del.textContent = 'Poista'; del.onclick = () => { if(confirm('Poistetaanko profiili?')) { try { persist(profiles.filter(x=>x.name!==p.name)); } catch(e) { status(e.message); } } };
        row.append(label,use,del); q('#profilelist').append(row);
    });
    select.value = previous;
}
function saveProfile() {
    try {
        if (mode !== 'mask' || !file || !fields.length) throw Error('Lataa käsiteltävä aineisto ensin.');
        const name = q('#profilename').value.trim();
        if (!name) throw Error('Anna profiilille nimi.');
        if (profiles.some(p=>p.name===name) && !confirm('Korvataanko samanniminen profiili?')) return;
        persist([...profiles.filter(p=>p.name!==name),{name,digits:q('#digits').value,fields:fields.map(({name,method,prefix,on})=>({name,method,prefix,on}))}]);
        status('Profiili tallennettu.');
    } catch(e) { status('Tallennus epäonnistui: '+e.message); }
}
function applyProfile(name) {
    const p = profiles.find(x=>x.name===name);
    if (!p || mode !== 'mask' || !file) return status('Valitse profiili ja käsiteltävä aineisto ensin.');
    if (!confirm('Korvataanko nykyiset kenttävalinnat profiilin asetuksilla?')) return;
    const map = new Map(p.fields.map(f=>[f.name,f]));
    const current = new Set(fields.map(f=>f.name));
    fields.forEach(f=>{ const saved=map.get(f.name); if(saved) Object.assign(f,saved); else f.on=false; });
    q('#digits').value=p.digits;
    showPage('mask'); render();
    status('Profiili käytössä. Puuttuvia profiilikenttiä: '+p.fields.filter(f=>!current.has(f.name)).length+'. Uudet kentät jätettiin valitsematta.');
}
function showPage(next) {
    if (busy) return;
    page=next;
    const work=next==='mask'||next==='restore';
    q('#sourcepanel').hidden=!work; q('#fields').hidden=!work||mode==='restore'; q('#resultpanel').hidden=!work;
    q('#preview').hidden=!work||!cached;
    q('#report').hidden=!(reportReady&&(work||next==='reports'));
    q('#convertpanel').hidden=next!=='convert'; q('#profilespanel').hidden=next!=='profiles'; q('#reportempty').hidden=next!=='reports'||reportReady; q('#helppanel').hidden=next!=='help';
    q('#run').hidden=!work; q('#prev').hidden=!work||mode==='restore';
    q('#heading').textContent=({mask:'Käsittele aineistoa',restore:'Palauta alkuperäinen data',profiles:'Käsittelyprofiilit',reports:'Käsittelyraportti',help:'Ohjeet',convert:'Tiedostomuunnokset'})[next];
    for(const [id,target] of Object.entries({mask:'mask',restore:'restore',profilesnav:'profiles',reportsnav:'reports',helpnav:'help',convertnav:'convert'})) { const el=q('#'+id); el.classList.toggle('active',target===next); if(target===next) el.setAttribute('aria-current','page'); else el.removeAttribute('aria-current'); }
}
q('#profilesnav').onclick=()=>showPage('profiles');
q('#reportsnav').onclick=()=>showPage('reports');
q('#helpnav').onclick=()=>showPage('help');
q('#quicksave').onclick=()=>{showPage('profiles');q('#profilename').focus();};
q('#quickapply').onclick=()=>applyProfile(q('#quickprofile').value);
q('#saveprofile').onclick=saveProfile;
q('#exportprofiles').onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify({version:1,profiles},null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='datamask-profiilit.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);};
q('#importprofiles').onchange=async e=>{try {const f=e.target.files[0];if(!f)return;if(f.size>2*1024*1024)throw Error('Profiilitiedosto liian suuri.');const data=JSON.parse(await f.text());if(data.version!==1)throw Error('Tuntematon profiiliversio.');const incoming=validateProfiles(data.profiles);if(!confirm('Tuodaanko profiilit? Samannimiset profiilit korvataan.'))return;persist([...profiles.filter(p=>!incoming.some(x=>x.name===p.name)),...incoming]);status('Profiilit tuotu.');}catch(err){status(err.message);}finally{e.target.value='';}};
try { profiles=validateProfiles(JSON.parse(localStorage.getItem(profileKey)||'[]')); } catch(e) { status('Tallennettuja profiileja ei voitu lukea.'); }
renderProfiles(); showPage('mask');

let conversionUrl = null;
function clearConversion() {
    if (conversionUrl) URL.revokeObjectURL(conversionUrl);
    conversionUrl = null;
    q('#convertresult').replaceChildren();
}
q('#convertnav').onclick = () => showPage('convert');
q('#convertfile').onchange = () => {
    clearConversion();
    const f = q('#convertfile').files[0];
    const target = f?.name.toLowerCase().endsWith('.xlsx') ? '.json' : '.xlsx';
    q('#convertdirection').textContent = f ? (target === '.json' ? 'Excel → JSON' : 'JSON → Excel') : '';
    q('#convertname').value = f ? f.name.replace(/\.[^.]+$/, '') + target : '';
    q('#convertstatus').textContent = '';
};
q('#convertgo').onclick = async () => {
    if (busy) return;
    clearConversion();
    const f = q('#convertfile').files[0];
    if (!f || !/\.(json|xlsx)$/i.test(f.name) || f.size > 20*1024*1024) {
        q('#convertstatus').textContent = 'Valitse enintään 20 Mt JSON tai XLSX.';
        return;
    }
    busy = true;
    document.querySelectorAll('button,input,select').forEach(e => e.disabled = true);
    q('#convertstatus').textContent = 'Muunnetaan…';
    try {
        const source = f.name.toLowerCase().endsWith('.xlsx') ? '.xlsx' : '.json';
        const r = await fetch('/api', {method:'POST', headers:{'Content-Type':'application/json','X-DataMask-Token':q('meta[name=token]').content}, body:JSON.stringify({action:'convert',ext:source,data:await read(f)})});
        const j = await r.json();
        if (!r.ok) throw Error(j.error || 'Muunnos epäonnistui.');
        const bytes = Uint8Array.from(atob(j.data), c => c.charCodeAt(0));
        conversionUrl = URL.createObjectURL(new Blob([bytes], {type:j.ext === '.json' ? 'application/json' : 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}));
        const a = document.createElement('a');
        a.href = conversionUrl;
        a.download = (q('#convertname').value.trim().replace(/\.(json|xlsx)$/i,'') || 'muunnettu') + j.ext;
        a.textContent = 'Lataa muunnettu tiedosto';
        q('#convertresult').append(a);
        q('#convertstatus').textContent = 'Muunnos valmis. Tietueita: ' + j.count;
    } catch (e) { q('#convertstatus').textContent = e.message; }
    finally {
        busy = false;
        document.querySelectorAll('button,input,select').forEach(e => e.disabled = false);
        q('#rows').querySelectorAll('tr').forEach(tr => {
            const [check, method, prefix] = tr.querySelectorAll('input,select');
            method.disabled = !check.checked;
            prefix.disabled = !check.checked || !['random','sequence','fixed'].includes(method.value);
        });
    }
};
