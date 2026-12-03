let conversionUrl = null;
function clearConversion() {
    if (conversionUrl)
        URL.revokeObjectURL(conversionUrl);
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
    if (busy)
        return;
    clearConversion();
    const f = q('#convertfile').files[0];
    if (!f || !/\.(json|xlsx)$/i.test(f.name) || f.size > 20 * 1024 * 1024) {
        q('#convertstatus').textContent = 'Valitse enintään 20 Mt JSON tai XLSX.';
        return;
    }
    busy = true;
    document.querySelectorAll('button,input,select').forEach(e => e.disabled = true);
    q('#convertstatus').textContent = 'Muunnetaan…';
    try {
        const source = f.name.toLowerCase().endsWith('.xlsx') ? '.xlsx' : '.json';
        const r = await fetch('/api', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-DataMask-Token': q('meta[name=token]').content }, body: JSON.stringify({ action: 'convert', ext: source, data: await read(f) }) });
        const j = await r.json();
        if (!r.ok)
            throw Error(j.error || 'Muunnos epäonnistui.');
        const bytes = Uint8Array.from(atob(j.data), c => c.charCodeAt(0));
        conversionUrl = URL.createObjectURL(new Blob([bytes], { type: j.ext === '.json' ? 'application/json' : 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }));
        const a = document.createElement('a');
        a.href = conversionUrl;
        a.download = (q('#convertname').value.trim().replace(/\.(json|xlsx)$/i, '') || 'muunnettu') + j.ext;
        a.textContent = 'Lataa muunnettu tiedosto';
        q('#convertresult').append(a);
        q('#convertstatus').textContent = 'Muunnos valmis. Tietueita: ' + j.count;
    }
    catch (e) {
        q('#convertstatus').textContent = e.message;
    }
    finally {
        busy = false;
        document.querySelectorAll('button,input,select').forEach(e => e.disabled = false);
        q('#rows').querySelectorAll('tr').forEach(tr => {
            const [check, method, prefix] = tr.querySelectorAll('input,select');
            method.disabled = !check.checked;
            prefix.disabled = !check.checked || !['random', 'sequence', 'fixed'].includes(method.value);
        });
    }
};
