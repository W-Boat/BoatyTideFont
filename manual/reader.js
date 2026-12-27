(() => {
  const select = s => document.querySelector(s);
  const reader = select('.reader');
  const viewport = select('#viewport');
  const paper = select('#paper');
  const toolbar = select('.toolbar');
  const menu = select('#chapters');
  const toggle = select('#contents-toggle');
  const progress = select('#progress');
  const prev = select('#prev'), next = select('#next');
  const less = select('#smaller'), more = select('#larger'), reset = select('#scale');
  const narrow = matchMedia('(max-width:1024px)');
  const reduced = matchMedia('(prefers-reduced-motion:reduce)');
  const zooms = [1, 1.25, 1.5, 2, 2.5, 3];
  let current = -1, zoom = 0, effect;

  // Isolate the printed type sizes and palettes from the surrounding site.
  const root = paper.attachShadow({mode:'open'});
  const template = select('#edition');
  root.append(template.content);
  const book = root.querySelector('.book');
  const pages = [...root.querySelectorAll('section.page')];
  const number = i => String(i + 1).padStart(2, '0');
  // Two groups of three fish keep the Unicode values readable on narrow screens.
  const fish = root.querySelector('.radicals');
  const compact = document.createElement('div');
  compact.className = 'radicals-compact';
  for (const start of [1, 4]) {
    for (let row = 0; row < 6; row++) {
      for (const col of [0, start, start+1, start+2]) {
        compact.append(fish.children[row*7+col].cloneNode(true));
      }
    }
  }
  fish.after(compact);
  const links = pages.map((page, i) => {
    page.hidden = true;
    page.setAttribute('aria-label', page.dataset.title);
    const a = document.createElement('a');
    a.href = '#' + page.id;
    const label = document.createElement('span');
    label.textContent = number(i);
    a.append(label, page.dataset.title);
    menu.append(a);
    return a;
  });

  function placeMenu() {
    menu.style.setProperty('--menu-top', `${toolbar.getBoundingClientRect().bottom}px`);
  }
  function revealLink() {
    const a = links[current];
    const top = a.getBoundingClientRect().top - menu.getBoundingClientRect().top;
    if (top < 0) menu.scrollTop += top;
    if (top + a.offsetHeight > menu.clientHeight) menu.scrollTop += top + a.offsetHeight - menu.clientHeight;
  }
  function openMenu(on) {
    menu.toggleAttribute('data-open', on);
    toggle.setAttribute('aria-expanded', String(on));
    if (on) {
      placeMenu();
      revealLink();
      links[current].focus({preventScroll:true});
    }
  }
  toggle.onclick = () => openMenu(!menu.hasAttribute('data-open'));
  document.addEventListener('click', e => {
    if (!menu.contains(e.target) && !toggle.contains(e.target)) openMenu(false);
  });
  document.addEventListener('focusin', e => {
    if (!menu.contains(e.target) && !toggle.contains(e.target)) openMenu(false);
  });

  function fit() {
    if (current < 0) return;
    const width = viewport.clientWidth;
    const available = Math.max(490, window.innerHeight - reader.offsetTop - 30);
    const base = narrow.matches ? Math.min(width, 740) : Math.min(width, Math.floor(available / .7));
    const factor = zooms[zoom] * (narrow.matches ? 1 : base / 1440);
    reader.style.setProperty('--view-height', `${Math.ceil(base * .7)}px`);
    book.classList.toggle('flow', narrow.matches);
    book.style.width = `${narrow.matches ? base : 1440}px`;
    book.style.transformOrigin = 'top left';
    book.style.transform = `scale(${factor})`;
    paper.style.width = `${Math.round(base * zooms[zoom])}px`;
    paper.style.height = `${Math.ceil(book.offsetHeight * factor)}px`;
    if (menu.hasAttribute('data-open')) placeMenu();
    if (!narrow.matches) revealLink();
  }

  function setZoom(value) {
    const old = zooms[zoom];
    zoom = Math.max(0, Math.min(value, zooms.length - 1));
    less.disabled = zoom === 0;
    more.disabled = zoom === zooms.length - 1;
    reset.textContent = `${Math.round(zooms[zoom] * 100)}%`;
    const ratio = zooms[zoom] / old;
    const left = (viewport.scrollLeft + viewport.clientWidth / 2) * ratio - viewport.clientWidth / 2;
    const top = (viewport.scrollTop + viewport.clientHeight / 2) * ratio - viewport.clientHeight / 2;
    fit();
    viewport.scrollTo(left, narrow.matches ? 0 : top);
  }

  function show(i) {
    if (i < 0 || i >= pages.length) return;
    if (narrow.matches && menu.hasAttribute('data-open')) toggle.focus({preventScroll:true});
    openMenu(false);
    if (i === current) return;
    effect?.cancel();
    const last = current;
    if (last >= 0) {
      pages[last].hidden = true;
      links[last].removeAttribute('aria-current');
    }
    current = i;
    const page = pages[i];
    page.hidden = false;
    links[i].setAttribute('aria-current', 'page');
    prev.disabled = i === 0;
    next.disabled = i === pages.length - 1;
    const spoken = document.createElement('span');
    spoken.className = 'visually-hidden';
    spoken.textContent = `　${page.dataset.title}`;
    progress.replaceChildren(`${number(i)} / ${pages.length}`, spoken);
    document.title = `${page.dataset.title} · 舟汐体设计手册`;
    fit();
    viewport.scrollTo(0, 0);
    if (last >= 0 && window.scrollY) window.scrollTo({top:0,behavior:'instant'});
    if (last >= 0 && !reduced.matches && page.animate) {
      effect = page.animate([
        {opacity:.76,transform:`translateX(${i > last ? 7 : -7}px)`},
        {opacity:1,transform:'translateX(0)'}
      ], {duration:165,easing:'ease-out'});
    }
  }
  function go(i) {
    if (i < 0 || i >= pages.length) return;
    if (location.hash !== links[i].hash) history.pushState(null, '', links[i].hash);
    show(i);
  }
  function fromURL() {
    if (location.hash === '#main' && current >= 0) return;
    const hash = location.hash.slice(1);
    const numeric = /^(?:page=)?([0-9]+)$/.exec(hash);
    const i = numeric ? Number(numeric[1]) - 1 : pages.findIndex(p => p.id === hash);
    show(i >= 0 && i < pages.length ? i : 0);
  }
  function follow(e) {
    const anchor = e.target.closest('a[href^="#"]');
    if (!anchor || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    go(pages.findIndex(p => `#${p.id}` === anchor.hash));
  }
  menu.addEventListener('click', follow);
  root.addEventListener('click', follow);
  prev.onclick = () => go(current-1);
  next.onclick = () => go(current+1);
  less.onclick = () => setZoom(zoom-1);
  more.onclick = () => setZoom(zoom+1);
  reset.onclick = () => setZoom(0);
  const keys = {
    ArrowRight:next.onclick, PageDown:next.onclick, ArrowLeft:prev.onclick, PageUp:prev.onclick,
    Home:() => go(0), End:() => go(pages.length-1),
    '+':more.onclick, '=':more.onclick, '-':less.onclick, '0':reset.onclick
  };
  document.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest('input,textarea,select,[contenteditable],header')) return;
    if (menu.hasAttribute('data-open')) {
      if (e.key === 'Escape') { openMenu(false); toggle.focus(); }
      return;
    }
    if (Object.hasOwn(keys, e.key)) {
      e.preventDefault();
      keys[e.key]();
      if (menu.contains(e.target)) links[current].focus({preventScroll:true});
    }
  });
  window.addEventListener('hashchange', fromURL);
  let swipe;
  viewport.addEventListener('touchstart',event=>{
    swipe=event.touches.length===1 && zoom===0 && !event.composedPath().some(n=>n.tagName==='A') ? event.touches[0] : null;
  },{passive:true});
  viewport.addEventListener('touchcancel',()=>{swipe=null},{passive:true});
  viewport.addEventListener('touchend',event=>{
    if(!swipe)return;
    const end=event.changedTouches[0], dx=end.clientX-swipe.clientX,dy=end.clientY-swipe.clientY;
    swipe=null;
    if (Math.abs(dx)>Math.max(64,2.2*Math.abs(dy)) && !event.touches.length && document.getSelection().isCollapsed) go(current+(dx<0?1:-1));
  },{passive:true});
  window.addEventListener('popstate', fromURL);
  window.addEventListener('resize', fit);
  window.addEventListener('scroll', () => { if (menu.hasAttribute('data-open')) placeMenu(); }, {passive:true});
  narrow.addEventListener('change', () => { openMenu(false); setZoom(0); });
  new ResizeObserver(fit).observe(book);
  for (const node of document.querySelectorAll('.toolbar [hidden],.reader')) node.hidden = false;
  fromURL();
  setZoom(0);
})();
