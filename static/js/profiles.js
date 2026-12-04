const profileKey = 'datamask-profiles-v1';
const validMethods = new Set(['random', 'sequence', 'mask', 'fixed', 'remove', 'empty', 'keep', 'partial']);
let profiles = [];
function validateProfiles(data) {
    if (!Array.isArray(data) || data.length > 200)
        throw Error('Virheellinen profiilitiedosto.');
    const names = new Set();
    return data.map(p => {
        if (!p || typeof p.name !== 'string' || !p.name.trim() || p.name.length > 100 || names.has(p.name) || !['6', '8', '12', '16'].includes(p.digits) || !Array.isArray(p.fields) || p.fields.length > 10000)
            throw Error('Virheellinen profiili.');
        names.add(p.name);
        const seen = new Set();
        const items = p.fields.map(f => {
            if (!f || typeof f.name !== 'string' || seen.has(f.name) || !validMethods.has(f.method) || typeof f.prefix !== 'string' || typeof f.on !== 'boolean')
                throw Error('Virheellinen kenttäasetus.');
            if (f.method === 'partial' && (typeof f.separator !== 'string' || !f.separator || f.separator.length > 128 || !['first', 'last'].includes(f.part) || !['first', 'last'].includes(f.occurrence)))
                throw Error('Virheellinen osittaisen pseudonymisoinnin asetus.');
            seen.add(f.name);
            return { name: f.name, method: f.method, prefix: f.prefix, on: f.on, separator: f.separator ?? " - ", part: f.part ?? "first", occurrence: f.occurrence ?? "first" };
        });
        return { name: p.name, digits: p.digits, fields: items };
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
    select.replaceChildren(new Option('Valitse profiili', ''));
    q('#profilelist').replaceChildren();
    profiles.forEach(p => {
        select.add(new Option(p.name, p.name));
        const row = document.createElement('div');
        row.className = 'profile-row';
        const label = document.createElement('span');
        label.textContent = p.name + ' · ' + p.fields.filter(f => f.on).length + ' valittua kenttää';
        const use = document.createElement('button');
        use.textContent = 'Käytä';
        use.onclick = () => applyProfile(p.name);
        const del = document.createElement('button');
        del.textContent = 'Poista';
        del.onclick = () => { if (confirm('Poistetaanko profiili?')) {
            try {
                persist(profiles.filter(x => x.name !== p.name));
            }
            catch (e) {
                status(e.message);
            }
        } };
        row.append(label, use, del);
        q('#profilelist').append(row);
    });
    select.value = previous;
}
function saveProfile() {
    try {
        if (mode !== 'mask' || !file || !fields.length)
            throw Error('Lataa käsiteltävä aineisto ensin.');
        const name = q('#profilename').value.trim();
        if (!name)
            throw Error('Anna profiilille nimi.');
        if (profiles.some(p => p.name === name) && !confirm('Korvataanko samanniminen profiili?'))
            return;
        persist([...profiles.filter(p => p.name !== name), { name, digits: q('#digits').value, fields: fields.map(({ name, method, prefix, on, separator, part, occurrence }) => ({ name, method, prefix, on, separator: separator ?? " - ", part: part ?? "first", occurrence: occurrence ?? "first" })) }]);
        status('Profiili tallennettu.');
    }
    catch (e) {
        status('Tallennus epäonnistui: ' + e.message);
    }
}
function applyProfile(name) {
    const p = profiles.find(x => x.name === name);
    if (!p || mode !== 'mask' || !file)
        return status('Valitse profiili ja käsiteltävä aineisto ensin.');
    if (!confirm('Korvataanko nykyiset kenttävalinnat profiilin asetuksilla?'))
        return;
    const map = new Map(p.fields.map(f => [f.name, f]));
    const current = new Set(fields.map(f => f.name));
    fields.forEach(f => { const saved = map.get(f.name); if (saved)
        Object.assign(f, saved);
    else
        f.on = false; });
    q('#digits').value = p.digits;
    showPage('mask');
    render();
    status('Profiili käytössä. Puuttuvia profiilikenttiä: ' + p.fields.filter(f => !current.has(f.name)).length + '. Uudet kentät jätettiin valitsematta.');
}
function showPage(next) {
    if (busy)
        return;
    page = next;
    const work = next === 'mask' || next === 'restore';
    q('#sourcepanel').hidden = !work;
    q('#fields').hidden = !work || mode === 'restore';
    q('#resultpanel').hidden = !work;
    q('#preview').hidden = !work || !cached;
    q('#report').hidden = !(reportReady && (work || next === 'reports'));
    q('#convertpanel').hidden = next !== 'convert';
    q('#profilespanel').hidden = next !== 'profiles';
    q('#reportempty').hidden = next !== 'reports' || reportReady;
    q('#helppanel').hidden = next !== 'help';
    q('#run').hidden = !work;
    q('#prev').hidden = !work || mode === 'restore';
    q('#heading').textContent = ({ mask: 'Käsittele aineistoa', restore: 'Palauta alkuperäinen data', profiles: 'Käsittelyprofiilit', reports: 'Käsittelyraportti', help: 'Ohjeet', convert: 'Tiedostomuunnokset' })[next];
    for (const [id, target] of Object.entries({ mask: 'mask', restore: 'restore', profilesnav: 'profiles', reportsnav: 'reports', helpnav: 'help', convertnav: 'convert' })) {
        const el = q('#' + id);
        el.classList.toggle('active', target === next);
        if (target === next)
            el.setAttribute('aria-current', 'page');
        else
            el.removeAttribute('aria-current');
    }
}
q('#profilesnav').onclick = () => showPage('profiles');
q('#reportsnav').onclick = () => showPage('reports');
q('#helpnav').onclick = () => showPage('help');
q('#quicksave').onclick = () => { showPage('profiles'); q('#profilename').focus(); };
q('#quickapply').onclick = () => applyProfile(q('#quickprofile').value);
q('#saveprofile').onclick = saveProfile;
q('#exportprofiles').onclick = () => { const u = URL.createObjectURL(new Blob([JSON.stringify({ version: 1, profiles }, null, 2)], { type: 'application/json' })); const a = document.createElement('a'); a.href = u; a.download = 'datamask-profiilit.json'; a.click(); setTimeout(() => URL.revokeObjectURL(u), 1000); };
q('#importprofiles').onchange = async (e) => { try {
    const f = e.target.files[0];
    if (!f)
        return;
    if (f.size > 2 * 1024 * 1024)
        throw Error('Profiilitiedosto liian suuri.');
    const data = JSON.parse(await f.text());
    if (data.version !== 1)
        throw Error('Tuntematon profiiliversio.');
    const incoming = validateProfiles(data.profiles);
    if (!confirm('Tuodaanko profiilit? Samannimiset profiilit korvataan.'))
        return;
    persist([...profiles.filter(p => !incoming.some(x => x.name === p.name)), ...incoming]);
    status('Profiilit tuotu.');
}
catch (err) {
    status(err.message);
}
finally {
    e.target.value = '';
} };
try {
    profiles = validateProfiles(JSON.parse(localStorage.getItem(profileKey) || '[]'));
}
catch (e) {
    status('Tallennettuja profiileja ei voitu lukea.');
}
renderProfiles();
showPage('mask');
