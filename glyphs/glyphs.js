(() => {
  'use strict';

  const $ = selector => document.querySelector(selector);
  const {blocks, properties, standard, extras} = window.BoatyTideCatalog;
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

  function find(value) {
    if (!value) return all;
    const raw = value.trim();
    if (/^name:/i.test(raw)) {
      const query = raw.slice(5).trim().toUpperCase();
      return all.filter(char => unicodeName(char).includes(query));
    }
    if (!/^(?:U\+|0x)/i.test(raw)) return byText(raw ? raw.replace(/\s/gu, '') : value);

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
    return codes.some(cp => cp > 0x10ffff) ? [] : byText(codes.map(cp => String.fromCodePoint(cp)));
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
  addOptions('字表与字样', [
    ['signature', '舟汐字样'], ['all', '全部码位'], ['han', '全部汉字'], ['standard', '通用规范汉字表'],
    ['extensions', '汉字扩展 A–E'], ['latin', '英文字母与数字'], ['marks', '标点选集'],
    ['symbols', '符号选集'], ['scripts', '多语种选集'], ['sail', '帆船 U+E000'], ['search', '按输入查找']
  ]);
  addOptions('Unicode 区段', blocks.map(({label, chars}, i) => {
    groups.set(String(i), [...chars]);
    return [String(i), label];
  }));
  addOptions('其他', [['extras', '未编码字形']]);
  const reflectMenu = window.tideSelect(menu);
  const range = $('#faceRange');

  function describe(item, index = face) {
    if (typeof item !== 'string') {
      return {title: `GID ${item.gid}`, caption: `${item.label} · 无独立码位`,
        width: item.widths[index], path: item.paths[index]};
    }
    const [name, widths = 1000, kind, paths] = properties[item.codePointAt(0)] || [];
    const width = Array.isArray(widths) ? widths[index] : widths;
    const parts = [blocks[blockFor.get(item)].label];
    if (normative.has(item)) parts.push('通用规范汉字');
    if (name) parts.push(name === 'SAIL' ? '帆船' : name);
    if (kind === 'space') parts.push('空白字符');
    if (kind === 'soft') parts.push('仅在断行时显示');
    if (kind === 'mark' && !width) parts.push('虚圈为定位参考');
    return {title: code(item), caption: parts.join(' · '), width, path: paths?.[index], kind, char: item};
  }

  function svg(tag, attrs) {
    const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    return element;
  }

  // The vertical origin and em square remain fixed. Center by advance, not by ink bounds.
  function drawing(info, index, guides = true) {
    const origin = (1000 - info.width) / 2;
    const canvas = svg('svg', {viewBox: '-185 -240 1370 1300', 'aria-hidden': true});
    if (guides) {
      canvas.append(
        svg('path', {class: 'frame', d: 'M0 -110H1000V890H0ZM500 -110V890M0 390H1000'}),
        svg('path', {class: 'diagonals', d: 'M0 -110L1000 890M1000 -110L0 890'}),
        svg('path', {class: 'measure', d: `M${origin} 937v52m0 -26h${info.width}m0 -26v52`})
      );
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
      text.textContent = info.char;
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
      const [first, ...rest] = info.caption.split(' · ');
      caption.append(first);
      if (rest.length) {
        const separator = document.createElement('span'), details = document.createElement('span');
        separator.className = 'separator';
        separator.textContent = ' · ';
        details.textContent = rest.join(' · ');
        caption.append(separator, details);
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
      if(preview.char && window.tideOutlines?.[preview.char]) preview.path=window.tideOutlines[preview.char][i];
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
        button.className = info.width > 1100 ? 'glyph wide' : 'glyph';
        button.textContent = info.char;
      }
      button.onclick = () => select(i);
      cells.append(button);
    }
    grid.style.fontWeight = styles[face][0];
    grid.replaceChildren(cells);
    grid.hidden = !items.length;
    $('#empty').hidden = !!items.length;
    $('#count').textContent = number(items.length) + (items === extras ? ' 个未编码字形' : ' 个码位');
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

  for (const button of $('#links').children) button.onclick = () => pick(button.dataset.quick);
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
