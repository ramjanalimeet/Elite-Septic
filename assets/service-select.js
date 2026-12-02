// Accessible, searchable service choices; the original select remains the form value.
(() => {
  let sequence = 0;
  let active = null;
  const chevron = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="m7 10 5 5 5-5"/></svg>';
  function enhance(select) {
    if (!select || select.eliteSelect) return;
    const required = select.required || select.getAttribute('aria-required') === 'true';
    const id = `elite-service-${++sequence}`;
    const wrapper = document.createElement('div'); wrapper.className = 'elite-service-select';
    const button = document.createElement('button'); button.type = 'button'; button.id = id;
    button.className = 'elite-service-trigger'; button.setAttribute('role', 'combobox');
    button.setAttribute('aria-haspopup', 'listbox'); button.setAttribute('aria-controls', id + '-list');
    button.setAttribute('aria-expanded', 'false'); button.setAttribute('aria-required', String(required));
    const text = document.createElement('span'); text.id = id + '-value';
    button.append(text); button.insertAdjacentHTML('beforeend', chevron);
    const label = [...select.labels || []][0];
    const accessibleLabel = document.createElement('span');
    accessibleLabel.id = id + '-label'; accessibleLabel.className = 'elite-service-label';
    accessibleLabel.textContent = label ? [...label.childNodes]
      .filter(node => node.nodeType === 3 || (node.nodeType === 1 && !node.contains(select) && node.getAttribute('aria-hidden') !== 'true'))
      .map(node => node.textContent).join(' ').replace(/\s+/g, ' ').trim() : 'Service needed';
    wrapper.append(accessibleLabel);
    if (label) {
      label.htmlFor = button.id;
      button.setAttribute('aria-labelledby', accessibleLabel.id + ' ' + text.id);
    } else button.setAttribute('aria-label', 'Service needed');
    const panel = document.createElement('div'); panel.className = 'elite-service-panel'; panel.hidden = true;
    const search = document.createElement('input'); search.type = 'search'; search.className = 'elite-service-search';
    search.placeholder = 'Search services…'; search.autocomplete = 'off';
    search.setAttribute('aria-label', 'Search services'); search.setAttribute('aria-controls', id + '-list');
    const list = document.createElement('div'); list.id = id + '-list'; list.className = 'elite-service-options';
    list.setAttribute('role', 'listbox'); list.setAttribute('aria-label', 'Services');
    const empty = document.createElement('p'); empty.className = 'elite-service-empty';
    empty.textContent = 'No matching service. Try another word.'; empty.setAttribute('role', 'status'); empty.hidden = true;
    panel.append(search, list, empty);
    const error = document.createElement('span'); error.id = id + '-error'; error.className = 'elite-service-error';
    error.textContent = 'Please choose a service.'; error.setAttribute('role', 'alert'); error.hidden = true;
    select.before(wrapper); wrapper.append(select, button, panel, error);
    if (label?.contains(wrapper)) {
      const field = document.createElement('div'); field.className = 'elite-service-field';
      label.before(field); field.append(label, wrapper);
    }
    select.classList.add('elite-native-select'); select.tabIndex = -1;
    select.setAttribute('aria-hidden', 'true'); select.required = false;
    const items = [...select.options].filter(option => option.value && !option.disabled).map((option, index) => {
      const node = document.createElement('div'); node.className = 'elite-service-option';
      node.id = id + '-option-' + index; node.setAttribute('role', 'option');
      const name = document.createElement('span'); name.textContent = option.textContent;
      const check = document.createElement('span'); check.className = 'elite-service-check'; check.textContent = '✓'; check.setAttribute('aria-hidden', 'true');
      node.append(name, check); list.append(node);
      const item = {option, node};
      node.addEventListener('pointerdown', event => event.preventDefault());
      node.addEventListener('pointermove', () => highlight(item, false));
      node.addEventListener('click', event => { event.preventDefault(); choose(item); });
      return item;
    });
    let highlighted = null;
    function visible() { return items.filter(item => !item.node.hidden); }
    function highlight(item, scroll = true) {
      if (!scroll && highlighted === item && !panel.hidden) return;
      highlighted = item;
      items.forEach(entry => entry.node.classList.toggle('is-active', entry === item));
      for (const control of [button, search]) {
        if (item) control.setAttribute('aria-activedescendant', item.node.id);
        else control.removeAttribute('aria-activedescendant');
      }
      if (item && scroll) {
        const top = item.node.offsetTop, bottom = top + item.node.offsetHeight;
        if (top < list.scrollTop) list.scrollTop = top;
        else if (bottom > list.scrollTop + list.clientHeight) list.scrollTop = bottom - list.clientHeight;
      }
    }
    function filter() {
      const query = search.value.toLowerCase().trim();
      items.forEach(item => item.node.hidden = !item.option.textContent.toLowerCase().includes(query));
      empty.hidden = visible().length > 0;
      highlight(visible().find(item => item.option.value === select.value) || visible()[0] || null, false);
      list.scrollTop = 0;
    }
    function place() {
      if (panel.hidden) return;
      const rect = button.getBoundingClientRect();
      const dialog = select.closest('dialog');
      const viewportBottom = window.visualViewport ? visualViewport.offsetTop + visualViewport.height : innerHeight;
      const bounds = dialog?.getBoundingClientRect();
      const heading = dialog?.querySelector('.elite-quote-heading')?.getBoundingClientRect();
      const top = Math.max(8, bounds ? bounds.top + 8 : 8, heading ? heading.bottom + 4 : 8);
      const bottom = Math.min(viewportBottom - 8, bounds ? bounds.bottom - 8 : viewportBottom - 8);
      const below = bottom - rect.bottom - 7, above = rect.top - top - 7;
      const upward = below < 210 && above > below;
      wrapper.classList.toggle('opens-up', upward);
      panel.style.setProperty('--elite-list-height', Math.max(55, Math.min(224, (upward ? above : below) - 54)) + 'px');
    }
    function close(restore = false) {
      panel.hidden = true; button.setAttribute('aria-expanded', 'false');
      button.removeAttribute('aria-activedescendant'); search.removeAttribute('aria-activedescendant');
      if (active?.select === select) active = null;
      if (restore) button.focus({preventScroll: true});
    }
    function open() {
      active?.close();
      active = {select, wrapper, panel, close, place};
      search.value = ''; filter(); panel.hidden = false; button.setAttribute('aria-expanded', 'true');
      place();
      list.scrollTop = 0;
    }
    function clearError() { error.hidden = true; button.removeAttribute('aria-invalid'); button.removeAttribute('aria-describedby'); }
    function refresh() {
      text.textContent = select.value ? select.selectedOptions[0].textContent : 'Select a service';
      button.classList.toggle('has-value', !!select.value);
      items.forEach(item => item.node.setAttribute('aria-selected', String(item.option.value === select.value)));
      if (select.value) clearError();
    }
    function choose(item) {
      select.value = item.option.value; refresh(); close(true);
      select.dispatchEvent(new Event('input', {bubbles: true}));
      select.dispatchEvent(new Event('change', {bubbles: true}));
    }
    function keys(event) {
      const input = event.target === search;
      if (event.key === 'Escape' && !panel.hidden) { event.preventDefault(); event.stopPropagation(); close(true); return; }
      if (event.key === 'Tab') { close(true); return; }
      if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
        event.preventDefault();
        const wasClosed = panel.hidden;
        if (wasClosed) open();
        const choices = visible();
        let index = choices.indexOf(highlighted);
        if (event.key === 'Home') index = 0;
        else if (event.key === 'End') index = choices.length - 1;
        else if (!wasClosed) index = (index + (event.key === 'ArrowDown' ? 1 : -1) + choices.length) % choices.length;
        highlight(choices[index] || null); return;
      }
      if (event.key === 'Enter' || (!input && event.key === ' ')) {
        event.preventDefault();
        if (panel.hidden) open(); else if (highlighted) choose(highlighted);
      } else if (!input && event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
        event.preventDefault(); if (panel.hidden) open(); search.focus({preventScroll:true}); search.value += event.key; filter();
      }
    }
    button.addEventListener('click', () => panel.hidden ? open() : close());
    button.addEventListener('keydown', keys); search.addEventListener('keydown', keys); search.addEventListener('input', filter);
    panel.addEventListener('click', event => { event.stopPropagation(); if (!event.target.closest('input')) event.preventDefault(); });
    select.addEventListener('change', refresh);
    select.form?.addEventListener('reset', () => requestAnimationFrame(() => { close(); clearError(); refresh(); }));
    select.eliteSelect = {
      close, refresh,
      validate() {
        if (!required || select.value) { clearError(); return true; }
        error.hidden = false; button.setAttribute('aria-invalid', 'true'); button.setAttribute('aria-describedby', error.id);
        button.focus(); return false;
      }
    };
    refresh();
  }
  document.addEventListener('pointerdown', event => { if (active && !active.wrapper.contains(event.target)) active.close(); }, {passive:true});
  document.addEventListener('scroll', event => {
    if (!active || active.panel.contains(event.target)) return;
    if (event.target === document || event.target === document.documentElement || event.target === document.body) active.close();
    else resize();
  }, {capture:true,passive:true});
  let frame = 0;
  function resize() {
    if (!active || frame) return;
    frame = requestAnimationFrame(() => { frame = 0; active?.place(); });
  }
  window.addEventListener('resize', resize, {passive:true});
  window.visualViewport?.addEventListener('resize', resize, {passive:true});
  window.EliteServiceSelect = {enhance, close: () => active?.close(true), isOpen: () => !!active};
  document.querySelectorAll('form.frm-fluent-form select[name=dropdown]').forEach(enhance);
})();
