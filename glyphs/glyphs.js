(() => {
  'use strict';

  const $ = selector => document.querySelector(selector);
  const {blocks, properties, standard, extras, gids = [], rules = {}} = window.BoatyTideCatalog;
  const styles = [[300, '细体'], [400, '常规'], [500, '中等'], [600, '半粗'], [700, '粗体']];
  const number = n => n.toLocaleString('en-US');
  const code = char => 'U+' + char.codePointAt(0).toString(16).toUpperCase().padStart(4, '0');
  const unicodeName = char => properties[char.codePointAt(0)]?.[0] || `CJK UNIFIED IDEOGRAPH-${code(char).slice(2)}`;
  const blockFor = new Map();
  blocks.forEach((group, index) => {
    for (const char of group.chars) blockFor.set(char, index);
  });
  const all = Array.from(blockFor.keys());
  const han = all.filter(char => blocks[blockFor.get(char)].han);
  const extensions = han.filter(char => blocks[blockFor.get(char)].han === 'extension');
  const compatibility = all.filter(char => /[\uF900-\uFAFF\u{2F800}-\u{2FA1F}]/u.test(char));
  const letters = blocks.filter(group => group.han === 'extension').map(group => group.label.slice(-1));
  const normative = new Set(standard);
  const byText = text => Array.from(new Set(text)).filter(char => blockFor.has(char));

  const groups = new Map([
    ['signature', byText('舟汐体潮水海浪风岸岛春江花月夜山川日星云港湾灯塔晨雾渔船归航BoatyTide\uE0000123456789，。！？「」《》—…')],
    ['all', all], ['han', han], ['standard', [...standard]], ['extensions', extensions],
    ['latin', byText('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789')],
    ['marks', byText('，。！？、；：“”‘’《》〈〉「」『』【】（）〔〕…—～·,.!?;:\'"()[]{}-–/\\%‰@#&*+=×÷≤≥≠')],
    ['symbols', byText('→≠Ⅱ≈☂☏♫←↑↓↔↕↗⇄⇌⇒⇔ⅠⅢⅣⅧⅫ∑∫√∞≡≤≥±×÷∈∪∩△◇◉◐◒☀☁☃☎☞★☆♩♪♬♭♮♯')],
    ['scripts', byText('ξЖぼΘΩάψΐΏЁДЩЯїўЙюあかぎさぱゔんアイヴボッツㄅㄆㄇㄈㄩﾡﾢﾣﾤǚẄẤỵƠắĐœŁñ')],
    ['sail', ['\uE000']], ['extras', extras]
  ]);

  const labels = {locl: '日文字形', uvs: '变体序列', vert: '竖排字形', ccmp: '组合字形'};
  const byGid = new Map(gids.map((gid, i) => [gid, all[i]]));
  const gidFor = new Map(gids.map((gid, i) => [all[i], gid]));
  for (const row of extras) byGid.set(row.gid, row);
  // The same GID can have several spellings. Preserve the input (including
  // selectors), while taking the advance from the actual target glyph.
  const related = new Map(), sequences = new Map();
  function relate(base, item) {
    if (!related.has(base)) related.set(base, []);
    related.get(base).push(item);
  }
  for (const [kind, label] of Object.entries(labels)) {
    const rows = Object.entries(rules[kind] || {}).map(([text, gid]) => {
      const item = {gid, kind, label, text};
      relate(String.fromCodePoint(text.codePointAt(0)), item);
      if (kind === 'uvs' || kind === 'ccmp') sequences.set(text, item);
      return item;
    });
    if (rows.length) groups.set(kind, rows);
  }
  for (const [base, gid] of Object.entries(rules.legacy || {})) relate(base, byGid.get(gid));

  // Compose only the kana pairs that already have a code point. Normalizing
  // the entire query would silently replace many compatibility ideographs.
  function inputChars(text) {
    const kana = text.replace(/[\u3040-\u30ff][\u3099\u309a]/gu, pair => {
      const composed = pair.normalize('NFC');
      return blockFor.has(composed) ? composed : pair;
    });
    return [...kana];
  }

  function byInput(chars, includeForms, tag) {
    const matches = new Set();
    for (let i = 0; i < chars.length; i++) {
      const char = chars[i], next = chars[i + 1];
      if (includeForms && /\s/u.test(char)) continue;
      const item = next && sequences.get(char + next);
      const selector = next && /\p{Variation_Selector}/u.test(next);
      if (tag) {
        const text = item || selector ? char + next : char;
        for (const row of related.get(char) || []) {
          if (row.kind === tag && row.text.startsWith(text)) matches.add(row);
        }
        if (item || selector) i++;
        continue;
      }
      if (item) {
        matches.add(item);
        i++;
      } else if (selector) {
        i++; // An unsupported sequence must not look like a supported base.
      } else if (blockFor.has(char)) {
        matches.add(char);
        if (includeForms && chars.length === 1) {
          for (const form of related.get(char) || []) matches.add(form);
        }
      }
    }
    return [...matches];
  }

  function find(value) {
    if (!value) return all;
    const raw = value.trim();
    const gid = raw.match(/^gid\s*:?\s*(\d+)$/i);
    if (gid) return byGid.has(+gid[1]) ? [byGid.get(+gid[1])] : [];
    const feature = raw.match(/^(ja|locl|vert|ccmp|uvs):\s*(.*)$/i);
    if (feature) {
      const tag = feature[1].toLowerCase().replace(/^ja$/, 'locl');
      return feature[2] ? byInput(inputChars(feature[2]), false, tag) : groups.get(tag) || [];
    }
    if (/^name:/i.test(raw)) {
      const query = raw.slice(5).trim().toUpperCase();
      return all.filter(char => unicodeName(char).includes(query))
        .concat(extras.filter(row => row.label.toUpperCase().includes(query)));
    }
    if (!/^(?:U\+|0x)/i.test(raw)) return byInput(inputChars(raw || value), !!raw);

    const range = raw.match(/^(?:U\+|0x)([\da-f]{1,6})\s*(?:[-~–—～]|\.\.)\s*(?:U\+|0x)?([\da-f]{1,6})$/i);
    if (range) {
      const [a, b] = range.slice(1).map(part => parseInt(part, 16));
      const low = Math.min(a, b), high = Math.max(a, b);
      if (high > 0x10ffff) return [];
      return all.filter(char => char.codePointAt(0) >= low && char.codePointAt(0) <= high);
    }
    const parts = raw.split(/[\s,，]+/);
    if (!parts.every(part => /^(?:U\+|0x)[\da-f]{1,6}$/i.test(part))) return [];
    const codes = parts.map(part => parseInt(part.slice(2), 16));
    return codes.some(cp => cp > 0x10ffff) ? [] : byInput(codes.map(cp => String.fromCodePoint(cp)), false);
  }

  const search = $('#search'), menu = $('#blocks'), grid = $('#cells'), page = $('#page');
  const proof = $('#proof'), proofList = $('#proofList');
  const pageSize = 60;
  let items = [], position = 0, face = 1, zoom = null;
  const pageIndex = () => Math.floor(position / pageSize);

  function addOptions(label, entries) {
    const section = document.createElement('optgroup');
    section.label = label;
    for (const [key, title] of entries) {
      const suffix = groups.has(key) ? ` · ${number(groups.get(key).length)}` : '';
      section.append(new Option(title + suffix, key));
    }
    menu.append(section);
  }
  if (compatibility.length) groups.set('compatibility', compatibility);
  addOptions('字表与字样', [
    ['signature', '舟汐字样'], ['all', '全部码位'], ['han', '统一汉字'], ['standard', '通用规范汉字表'],
    ['extensions', `汉字扩展 ${letters[0]}–${letters.at(-1)}`],
    ...(compatibility.length ? [['compatibility', '全部兼容汉字']] : []),
    ['latin', '英文字母与数字'], ['marks', '标点选集'],
    ['symbols', '符号选集'], ['scripts', '多语种选集'], ['sail', '帆船 U+E000'], ['search', '按输入查找']
  ]);
  addOptions('字形与序列', [...Object.entries(labels).filter(([key]) => groups.has(key)), ['extras', '未编码字形']]);
  addOptions('Unicode 区段', blocks.map(({label, chars}, i) => {
    groups.set(String(i), [...chars]);
    return [String(i), label];
  }));
  const reflectMenu = window.tideSelect(menu);
  const range = $('#faceRange');

  function describe(item, index = face) {
    if (typeof item !== 'string') {
      const target = byGid.get(item.gid);
      const widths = typeof target === 'string' ? properties[target.codePointAt(0)]?.[1] ?? 1000 : target.widths;
      const codes = item.text ? [...item.text].map(code).join(' ') : '';
      return {title: `GID ${item.gid}`, caption: [item.label, codes].filter(Boolean).join(' · '),
        ...metrics(widths, index), path: target.paths?.[index], kind: item.kind, char: item.text};
    }
    const [name, widths = 1000, kind, paths] = properties[item.codePointAt(0)] || [];
    const dimensions = metrics(widths, index);
    const parts = [blocks[blockFor.get(item)].label];
    if (normative.has(item)) parts.push('通用规范汉字');
    if (name) parts.push(name === 'SAIL' ? '帆船' : name);
    if (kind === 'space') parts.push('空白字符');
    if (kind === 'soft') parts.push('仅在断行时显示');
    if (kind === 'mark' && !dimensions.width) parts.push('虚圈为定位参考');
    if (gidFor.has(item)) parts.push('GID ' + gidFor.get(item));
    return {title: code(item), caption: parts.join(' · '), ...dimensions, path: paths?.[index], kind, char: item};
  }

  function metrics(widths, index) {
    return Array.isArray(widths)
      ? {width: widths[index], square: widths.every(w => w === 1000)}
      : {width: widths, square: widths === 1000};
  }

  function renderText(node, info) {
    node.classList.add('glyph');
    if (info.kind === 'locl') node.setAttribute('lang', 'ja');
    if (info.kind === 'vert') node.classList.add('vertical');
    node.textContent = info.char;
  }

  function svg(tag, attrs) {
    const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    return element;
  }

  // Fit the same em square at every weight. Side bearings and baseline stay intact.
  function drawing(info, index, guides = true) {
    // Ideographic tone marks attach to the trailing edge of the preceding full em.
    const origin = /^[\u302A-\u302D]$/u.test(info.char) ? 1000 : (1000 - info.width) / 2;
    const viewBox = info.square ? '-56 -172 1112 1196' : info.kind === 'mark'
      ? '-56 -310 1112 1400' : '-172 -238 1344 1328';
    const canvas = svg('svg', {viewBox, 'aria-hidden': true});
    if (guides) {
      canvas.append(
        svg('path', {class: 'frame', d: 'M0 -110H1000V890H0ZM500 -110V890M0 390H1000'}),
        svg('path', {class: 'diagonals', d: 'M0 -110L1000 890M1000 -110L0 890'})
      );
      if (info.width) canvas.append(svg('path', {class: 'measure', d: `M${origin} 937v52m0 -26h${info.width}m0 -26v52`}));
    }
    if (info.kind === 'mark' && !info.width) {
      canvas.append(svg('circle', {cx: 500, cy: 493, r: 229, fill: 'none', stroke: 'currentColor',
        'stroke-opacity': .42, 'stroke-width': 46, 'stroke-dasharray': '2 87.93', 'stroke-linecap': 'round'}));
    }
    if (info.path) {
      canvas.append(svg('path', {fill: 'currentColor', transform: `translate(${origin} 765) scale(1 -1)`, d: info.path}));
    } else if (info.kind !== 'space') {
      const text = svg('text', {x: 500, y: 765, class: 'glyph', fill: 'currentColor', 'font-size': 1000,
        'font-family': 'Tide', 'font-weight': styles[index][0], 'text-anchor': 'middle'});
      renderText(text, info);
      canvas.append(text);
    }
    return canvas;
  }

  function pressed(button, on) {
    button.setAttribute('aria-pressed', String(on));
  }

  // A web-font request may outlive several weight changes. Only its own text
  // nodes should be revealed, and a system fallback must not stand in for Tide.
  const fonts = Array.from(document.fonts).filter(font => font.family.replace(/["']/g, '') === 'Tide');
  function showAdvance(container, output, width, index) {
    const value = document.createElement('span');
    output.replaceChildren(value);
    value.textContent = '进宽 ' + number(width);
    const font = fonts.find(f => Number(f.weight) === styles[index][0]);
    if (font?.status === 'loaded') return;
    const glyphs = container.querySelectorAll('.glyph:not(#alternates .glyph)');
    if (!glyphs.length) return;
    for (const node of glyphs) node.classList.add('waiting');
    value.textContent = '字形载入中';
    if (!font) { value.textContent = '字体未载入'; return; }
    font.load().then(() => {
      for (const node of glyphs) node.classList.remove('waiting');
      value.textContent = '进宽 ' + number(width);
    }, () => { value.textContent = '字体未载入'; });
  }

  function updateDetails() {
    const info = items.length ? describe(items[position]) : null;
    $('#detail').replaceChildren();
    $('#detail').disabled = !info;
    if (info) $('#detail').append(drawing(info, face));
    $('#cp').textContent = info?.title || '无结果';
    if (info) showAdvance($('.library'), $('#advance'), info.width, face);
    else $('#advance').replaceChildren();
    const caption = $('#subname');
    caption.replaceChildren();
    if (info) {
      for (const part of info.caption.split(' · ')) {
        if (caption.childNodes.length) {
          const separator = document.createElement('span');
          separator.className = 'separator';
          separator.textContent = ' · ';
          caption.append(separator);
        }
        const field = document.createElement('span');
        field.textContent = part;
        caption.append(field);
      }
    }
    $('#compareChar').hidden = !info;
    const alternatives = $('#alternates');
    alternatives.replaceChildren();
    if (info) styles.forEach(([wt,label],i) => {
      if (i === face) return;
      const node = document.createElement('button');
      node.title = `切换为${label} ${wt}`;
      node.setAttribute('aria-label',node.title);
      const preview = describe(items[position], i);
      if(!preview.kind && window.tideOutlines?.[preview.char]) preview.path=window.tideOutlines[preview.char][i];
      const thumb = drawing(preview,i,false);
      const caption = document.createElement('span');caption.textContent=wt;
      node.append(thumb,caption);
      if (thumb.querySelector('text')) {
        const font=fonts.find(f => Number(f.weight)===wt);
        if(font?.status!=='loaded'){
          thumb.classList.add('loading');
          font?.load().then(()=>thumb.classList.remove('loading'),()=>{caption.textContent='未载入'});
        }
      }
      node.onclick=()=>{setFace(i);range.focus({preventScroll:true})};
      alternatives.append(node);
    });
    for (const button of grid.children) {
      const selected = Number(button.dataset.idx) === position;
      pressed(button, selected);
      button.tabIndex = selected ? 0 : -1;
    }
  }

  function drawPage() {
    const start = pageIndex() * pageSize;
    const cells = document.createDocumentFragment();
    for (let i = start; i < Math.min(items.length, start + pageSize); i++) {
      const info = describe(items[i]);
      const button = document.createElement('button');
      button.dataset.idx = i;
      button.title = info.title;
      button.setAttribute('aria-label', `${info.char || ''} ${info.title} ${info.caption}`);
      if (info.kind === 'space') {
        button.className = 'space';
        button.textContent = info.title.slice(2);
      } else if (info.path) {
        button.append(drawing(info, face, false));
      } else {
        if (info.width > 1100) button.classList.add('wide');
        renderText(button, info);
      }
      button.onclick = () => select(i);
      cells.append(button);
    }
    grid.style.fontWeight = styles[face][0];
    grid.classList.toggle('short-set', items.length <= 5);
    grid.replaceChildren(cells);
    grid.hidden = !items.length;
    $('#empty').hidden = !!items.length;
    const unit = items === extras ? ' 个未编码字形' : items.some(item => typeof item !== 'string') ? ' 项' : ' 个码位';
    $('#count').textContent = number(items.length) + unit;
    const pages = Math.ceil(items.length / pageSize);
    page.value = pages ? pageIndex() + 1 : 0;
    page.disabled = pages < 2;
    $('#pages').textContent = '/ ' + pages;
    $('#prevPage').disabled = !pageIndex();
    $('#nextPage').disabled = pageIndex() + 1 >= pages;
    $('.page-turn').hidden = pages < 2;
    updateDetails();
  }

  function pick(key, target) {
    menu.value = key;
    reflectMenu();
    if (key !== 'search') search.value = '';
    for (const button of $('#links').children) pressed(button, button.dataset.quick === key);
    items = key === 'search' ? find(search.value) : groups.get(key);
    position = target ? items.indexOf(target) : 0;
    drawPage();
  }

  function select(next) {
    const before = pageIndex();
    position = Math.max(0, Math.min(items.length - 1, next));
    if (pageIndex() !== before) drawPage();
    else updateDetails();
    if (proof.open) updateProof();
  }

  function turn(value) {
    const target = Math.min(Math.ceil(items.length / pageSize), Math.max(1, Math.trunc(value) || 1));
    select((target - 1) * pageSize);
    page.value = target;
  }
  $('#prevPage').onclick = () => turn(pageIndex());
  $('#nextPage').onclick = () => turn(pageIndex() + 2);
  page.onchange = () => turn(page.value);
  page.onkeydown = event => {
    if (event.key === 'Enter') { event.preventDefault(); page.blur(); }
  };
  grid.onkeydown = event => {
    const columns = getComputedStyle(grid).gridTemplateColumns.split(' ').length;
    const delta = {ArrowRight: 1, ArrowLeft: -1, ArrowUp: -columns, ArrowDown: columns,
      PageDown: pageSize, PageUp: -pageSize}[event.key];
    if (!delta || event.altKey || event.metaKey || event.ctrlKey) return;
    event.preventDefault();
    select(position + delta);
    grid.querySelector('[aria-pressed=true]').focus();
  };

  function showFace(){
    range.value = styles[face][0];
    range.setAttribute('aria-valuetext',styles[face].join(' '));
    range.style.setProperty('--fill',face*25+'%');
    [...$('#ticks').children].forEach((tick,i)=>tick.classList.toggle('active',face===i));
  }
  function setFace(i){face=i;showFace();drawPage()}
  styles.forEach(([weight],i)=>{
    const tick = document.createElement('span');tick.textContent=weight;
    tick.onclick = () => {setFace(i);range.focus({preventScroll:true})};
    $('#ticks').append(tick);
  });
  range.oninput=()=>setFace(+range.value/100-3);
  showFace();

  for (const button of $('#links').children) {
    if (!groups.has(button.dataset.quick)) {
      const japanese = button.dataset.quick === 'locl';
      button.dataset.quick = japanese ? 'scripts' : 'sail';
      button.textContent = japanese ? '多语种' : '帆船';
    }
    button.onclick = () => pick(button.dataset.quick);
  }
  for (const tip of document.querySelectorAll('.forms-tip')) tip.hidden = !groups.has('uvs');
  menu.onchange = () => {
    pick(menu.value);
    if (menu.value === 'search') search.focus();
  };
  search.oninput = event => {
    if (!event.isComposing) pick(search.value ? 'search' : 'all');
  };
  search.oncompositionend = () => pick(search.value ? 'search' : 'all');
  search.onkeydown = event => {
    if (event.key === 'Enter' && !event.isComposing) grid.querySelector('[aria-pressed=true]')?.focus();
  };
  for (const button of document.querySelectorAll('[data-query]')) {
    button.onclick = () => {
      search.value = button.dataset.query;
      pick('search');
      search.focus();
    };
  }

  function setZoom(index) {
    zoom = index;
    for (const [i, figure] of [...proofList.children].entries()) {
      const button = figure.querySelector('button');
      figure.hidden = zoom !== null && zoom !== i;
      figure.classList.toggle('zoomed', zoom === i);
      button.title = zoom === i ? '返回五档对照' : '放大 ' + styles[i].join(' ');
      button.setAttribute('aria-label', button.title);
    }
    proofList.scrollTop = 0;
  }

  function updateProof() {
    const active = document.activeElement.dataset.w;
    $('#proofTitle').textContent = $('#cp').textContent;
    $('#proofName').textContent = $('#subname').textContent;
    proofList.replaceChildren();
    for (const [i, [weight, label]] of styles.entries()) {
      const info = describe(items[position], i);
      const figure = document.createElement('figure');
      const button = document.createElement('button');
      button.dataset.w = weight;
      button.append(drawing(info, i));
      button.onclick = () => {
        setZoom(zoom === i ? null : i);
        button.scrollIntoView({block: 'nearest', behavior: 'instant'});
      };
      const caption = document.createElement('figcaption');
      const advance = document.createElement('small');
      showAdvance(button, advance, info.width, i);
      caption.append(`${weight} ${label}`, advance);
      figure.append(button, caption);
      proofList.append(figure);
    }
    setZoom(zoom);
    if (active) proofList.querySelector(`[data-w="${active}"]`)?.focus();
    $('#proofIndex').textContent = `${number(position + 1)} / ${number(items.length)}`;
    $('#proofPrev').disabled = !position;
    $('#proofNext').disabled = position === items.length - 1;
  }

  $('#compareChar').onclick = $('#detail').onclick = () => {
    zoom = null;
    updateProof();
    proof.showModal();
  };
  $('#closeProof').onclick = () => proof.close();
  $('#proofPrev').onclick = () => select(position - 1);
  $('#proofNext').onclick = () => select(position + 1);
  proof.onkeydown = event => {
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      select(position + (event.key === 'ArrowLeft' ? -1 : 1));
    }
  };
  proof.onclick = event => {
    if (event.target !== proof) return;
    const rect = proof.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) proof.close();
  };

  function locate() {
    const match = location.hash.match(/^#U(?:\+|%2B)([\da-f]{1,6})$/i);
    if (!match) return false;
    if (proof.open) proof.close();
    const cp = parseInt(match[1], 16);
    const char = cp <= 0x10ffff && String.fromCodePoint(cp);
    if (blockFor.has(char)) pick(String(blockFor.get(char)), char);
    else {
      search.value = 'U+' + match[1];
      pick('search');
    }
    return true;
  }
  window.addEventListener('hashchange', locate);
  if (!locate()) pick('signature');
})();
