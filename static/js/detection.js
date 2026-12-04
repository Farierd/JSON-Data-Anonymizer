'use strict';
let detectionConfig = null;
const ruleStatus = message => q('#ruleStatus').textContent = message;
function drawRules() {
    const list = q('#ruleList');
    list.replaceChildren();
    if (!detectionConfig) return;
    detectionConfig.rules.forEach((rule, index) => {
        const card = document.createElement('article');
        card.className = 'field-card';
        function control(title, element) {
            const label = document.createElement('label');
            label.textContent = title;
            label.append(element);
            card.append(label);
        }
        for (const [key, title] of [['fields', 'Kenttänimet (pilkulla eroteltuna)'], ['prefix', 'Tunnistesana'], ['description', 'Kuvaus']]) {
            const input = document.createElement('input');
            input.value = key === 'fields' ? rule.fields.join(', ') : rule[key];
            input.oninput = () => rule[key] = key === 'fields' ? input.value.split(',').map(s => s.trim()) : input.value;
            control(title, input);
        }
        for (const [key, title, options] of [['group', 'Ryhmä', [['personal','Henkilötiedot'],['industry','Teollisuus'],['text','Vapaa teksti'],['it','IT'],['custom','Omat']]], ['match','Vastaavuus',[['exact','Tarkka kenttänimi'],['suffix','Kenttäpolun loppu']]]]) {
            const select = document.createElement('select');
            options.forEach(([value, label]) => select.add(new Option(label, value)));
            select.value = rule[key];
            select.onchange = () => rule[key] = select.value;
            control(title, select);
        }
        const enabled = document.createElement('input');
        enabled.type = 'checkbox'; enabled.checked = rule.enabled;
        enabled.onchange = () => rule.enabled = enabled.checked;
        control('Käytössä', enabled);
        const remove = document.createElement('button');
        remove.textContent = 'Poista sääntö';
        remove.onclick = () => { detectionConfig.rules.splice(index, 1); drawRules(); };
        card.append(remove); list.append(card);
    });
}
async function ruleAction(action) {
    if (busy) return;
    lock(true);
    try {
        detectionConfig = await api(action, action === 'detection_save' ? {config: detectionConfig, data: null} : {data: null});
        ruleStatus(action === 'detection_save' ? 'Säännöt tallennettu. Päivitä ehdotukset tarvittaessa.' : 'Säännöt ladattu.');
    } catch (e) { ruleStatus(e.message); }
    finally { lock(false); drawRules(); }
}
q('#rulesLoad').onclick = () => ruleAction('detection_get');
q('#rulesSave').onclick = () => { if (detectionConfig) ruleAction('detection_save'); else ruleStatus('Lataa säännöt ensin.'); };
q('#ruleAdd').onclick = () => {
    if (!detectionConfig) return ruleStatus('Lataa säännöt ensin.');
    detectionConfig.rules.push({fields:[''],prefix:'Data',description:'Oma sääntö',group:'custom',match:'exact',enabled:true});
    drawRules();
};
q('#detectAgain').onclick = async () => {
    if (busy || !file || mode !== 'mask') return ruleStatus('Valitse aineisto ensin.');
    lock(true);
    try {
        const result = await api('inspect', {detection_profile:q('#detectionProfile').value});
        fields.forEach(f => { f.suggestion = result.suggestions[f.name]; });
        ruleStatus('Ehdotukset päivitetty. Käsittelyvalinnat säilytetty.');
    } catch(e) { ruleStatus(e.message); }
    finally { lock(false); }
};
