// Filters for the infrastructure catalogue (/infraestrutura/).
//
// Within one group the options are alternatives (OR); groups combine (AND).
// Technique and access match single instruments, so "Análise térmica" plus
// "Multiusuário" shows a lab only when one of its instruments is both.
// The state of the filters is kept in the address (?tecnica=termica&uf=SP),
// so a filtered view can be linked to.
(function () {
  const panel = document.querySelector('[data-cat-filters]');
  if (!panel) return;
  panel.hidden = false;
  // On narrow screens the filters start folded so the results come first.
  const details = panel.querySelector('[data-cat-details]');
  if (details && !location.search && window.matchMedia('(max-width: 880px)').matches) details.open = false;

  const cards = Array.from(document.querySelectorAll('.lab-card'));
  const q = panel.querySelector('[data-cat-q]');
  const uf = panel.querySelector('select[name="uf"]');
  const count = document.querySelector('[data-cat-count]');
  const none = document.querySelector('[data-cat-none]');
  const clear = document.querySelector('[data-cat-clear]');

  const fold = (s) => (s || '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const checked = (name) => new Set(
    Array.from(panel.querySelectorAll(`input[name="${name}"]:checked`)).map((i) => i.value)
  );
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

  cards.forEach((card) => { card.dataset.fold = fold(card.dataset.search); });

  function apply() {
    const terms = fold(q.value).split(/\s+/).filter(Boolean);
    const cats = checked('tecnica');
    const acessos = checked('acesso');
    const setores = checked('setor');
    const byInstrument = cats.size > 0 || acessos.size > 0;
    let labs = 0;
    let equip = 0;

    cards.forEach((card) => {
      const items = Array.from(card.querySelectorAll('.lab-card__eq li'));
      let ok = terms.every((t) => card.dataset.fold.includes(t))
        && (!uf.value || card.dataset.uf === uf.value)
        && (setores.size === 0 || setores.has(card.dataset.setor));

      let matches = 0;
      items.forEach((li) => {
        const hit = (cats.size === 0 || cats.has(li.dataset.cat))
          && (acessos.size === 0 || acessos.has(li.dataset.acesso));
        li.classList.toggle('is-match', byInstrument && hit);
        li.classList.toggle('is-dim', byInstrument && !hit);
        if (li.hasAttribute('data-extra')) li.hidden = !(byInstrument && hit);
        if (hit) matches += 1;
      });
      if (byInstrument && matches === 0) ok = false;

      card.hidden = !ok;
      if (ok) {
        labs += 1;
        equip += matches;
      }
    });

    const filtered = terms.length > 0 || byInstrument || uf.value || setores.size > 0;
    count.innerHTML = `<strong>${plural(labs, 'laboratório', 'laboratórios')}</strong> · ${plural(equip, 'equipamento', 'equipamentos')}`;
    none.hidden = labs > 0;
    clear.hidden = !filtered;

    const params = new URLSearchParams();
    if (q.value.trim()) params.set('q', q.value.trim());
    cats.forEach((v) => params.append('tecnica', v));
    acessos.forEach((v) => params.append('acesso', v));
    if (uf.value) params.set('uf', uf.value);
    setores.forEach((v) => params.append('setor', v));
    const qs = params.toString();
    history.replaceState(null, '', qs ? `?${qs}` : location.pathname);
  }

  // Restore filters from the address.
  const start = new URLSearchParams(location.search);
  q.value = start.get('q') || '';
  ['tecnica', 'acesso', 'setor'].forEach((name) => {
    const wanted = start.getAll(name);
    panel.querySelectorAll(`input[name="${name}"]`).forEach((i) => { i.checked = wanted.includes(i.value); });
  });
  if (start.get('uf')) uf.value = start.get('uf');

  panel.addEventListener('input', apply);
  panel.addEventListener('change', apply);
  clear.addEventListener('click', () => {
    q.value = '';
    uf.value = '';
    panel.querySelectorAll('input[type="checkbox"]').forEach((i) => { i.checked = false; });
    apply();
    q.focus();
  });

  apply();
}());
