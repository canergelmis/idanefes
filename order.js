// Order panel: there is no checkout yet, so orders reach siparis@idanefes.com by email.
// The form posts to FormSubmit (formsubmit.co); if that fails, the visitor's own mail app opens with the order filled in.
(() => {
  const TO = 'siparis@idanefes.com';
  const ENDPOINT = 'https://formsubmit.co/ajax/' + TO; // after FormSubmit activation, swap the address for the random alias it gives
  const MAX = 12, $ = id => document.getElementById(id);
  const drawer = $('drawer'), scrim = $('scrim'), form = $('order'), status = $('order-status'), qtyIn = $('order-qty');
  if (!drawer || !form) return;
  const en = () => document.documentElement.lang === 'en';
  const t = (tr, enText) => (en() ? enText : tr);

  // quantity stepper on product cards
  const q = $('q');
  let n = 1;
  const set = v => { n = Math.max(1, Math.min(MAX, v)); q.value = q.textContent = n; };
  if (q) { $('minus').onclick = () => set(n - 1); $('plus').onclick = () => set(n + 1); }

  let last = null;
  const open = on => {
    drawer.classList.toggle('open', on); scrim.classList.toggle('on', on); drawer.setAttribute('aria-hidden', !on);
    if (on) { last = document.activeElement; setTimeout(() => form.querySelector('input:not([type=hidden]):not([tabindex="-1"])').focus({ preventScroll: true }), 300); }
    else if (last) last.focus({ preventScroll: true });
  };
  const start = count => {
    if (count) qtyIn.value = count;
    status.textContent = ''; status.className = 'order-status';
    form.hidden = false; $('order-done').hidden = true;
    open(true);
  };
  if ($('add')) $('add').onclick = () => { start(n); set(1); };
  document.querySelectorAll('[data-order]').forEach(el => el.addEventListener('click', ev => { ev.preventDefault(); start(); }));
  $('close').onclick = () => open(false); scrim.onclick = () => open(false);
  addEventListener('keydown', ev => { if (ev.key === 'Escape' && drawer.classList.contains('open')) open(false); });

  const mailto = data => {
    const body = Object.entries(data).filter(([k, v]) => !k.startsWith('_') && v).map(([k, v]) => `${k}: ${v}`).join('\n');
    return `mailto:${TO}?subject=${encodeURIComponent(data._subject || 'Sipariş')}&body=${encodeURIComponent(body)}`;
  };

  form.addEventListener('submit', async ev => {
    ev.preventDefault();
    if (form.elements._honey.value) return; // a bot filled the hidden field
    const data = Object.fromEntries(new FormData(form)); delete data._honey;
    data._subject = `Yeni sipariş: ${data['Ad soyad']} (${data['Adet']} × ${data['Ürün']})`;
    data._template = 'table'; data._captcha = 'false';
    const btn = form.querySelector('button[type=submit]');
    btn.disabled = true; status.className = 'order-status'; status.textContent = t('Gönderiliyor…', 'Sending…');
    try {
      const res = await fetch(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(data) });
      const out = await res.json().catch(() => ({}));
      if (!res.ok || String(out.success) !== 'true') throw new Error(out.message || res.status);
      form.reset(); form.hidden = true; $('order-done').hidden = false; status.textContent = '';
    } catch (e) {
      status.className = 'order-status err';
      status.innerHTML = t(
        `Form şu an gönderilemedi. <a href="${mailto(data)}">E-posta ile gönderin</a> ya da <a href="mailto:${TO}">${TO}</a> adresine yazın.`,
        `The form couldn't be sent just now. <a href="${mailto(data)}">Send it by email</a> or write to <a href="mailto:${TO}">${TO}</a>.`);
    } finally { btn.disabled = false; }
  });
})();
