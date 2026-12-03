'use strict';
{
    const media = matchMedia('(prefers-color-scheme: dark)');
    function theme() {
        let t = document.querySelector('#theme').value;
        document.documentElement.dataset.theme = t === 'auto' ? (media.matches ? 'dark' : 'light') : t;
        try {
            localStorage.setItem('datamask-theme', t);
        }
        catch { }
    }
    try {
        document.querySelector('#theme').value = localStorage.getItem('datamask-theme') || 'auto';
    }
    catch {
        document.querySelector('#theme').value = 'auto';
    }
    if (!document.querySelector('#theme').value)
        document.querySelector('#theme').value = 'auto';
    document.querySelector('#theme').onchange = theme;
    media.addEventListener('change', theme);
    theme();
}
