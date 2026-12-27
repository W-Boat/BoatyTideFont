(() => {
  const header = document.querySelector('header[data-nav]');
  if (!header) return;
  const {nav,root} = header.dataset;
  const home = nav === 'home' ? '' : root + 'index.html';
  const github = 'https://github.com/W-Boat/BoatyTideFont';
  const link = (name,to,text) => `<a href="${root + to}"${nav===name?' aria-current="page"':''}>${text}</a>`;
  header.innerHTML = `<a class="skip" href="#main">跳到正文</a>
    <nav class="site-nav wrap" aria-label="主导航">
      <a class="brand" href="${home || '#top'}" lang="en" aria-label="boatylab · 舟汐体首页">boatylab</a>
      <div class="site-links" id="siteMenu">
        <a href="${home}#specimen">字样</a>
        <a href="${home}#try">试排</a>
        ${link('glyphs','glyphs/index.html','查字')}
        ${link('manual','manual/index.html','设计手册')}
        <a href="${github}" class="mobile-git" lang="en">GitHub ↗</a>
      </div>
      <div class="site-tools">
        <a href="${github}" class="github" lang="en">GitHub<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 15 15 5M5 5h10v10"/></svg></a>
        ${nav==='home'?'<a class="go-get" href="#download">下载</a>':`<a class="go-get" href="${home}#download">下载字体</a>`}
        <button id="appearance" type="button" aria-label="切换至深色"><svg viewBox="0 0 24 24" aria-hidden="true"><path class="moon" d="M21 14.5A9.35 9.35 0 0 1 9.5 3a9.3 9.3 0 1 0 11.5 11.5Z"/><g class="sun"><circle cx="12" cy="12" r="4.8"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2m0-16-2 2M6 18l-2 2"/></g></svg></button>
        <button class="nav-toggle" aria-label="打开菜单" aria-expanded="false" aria-controls="siteMenu"><svg viewBox="0 0 24 24" aria-hidden="true"><path class="bars" d="M2 8h20M2 16h20"/><path class="cross" d="m5 5 14 14M5 19 19 5"/></svg></button>
      </div>
    </nav>`;
  const toggle = header.querySelector('.nav-toggle'), menu = header.querySelector('#siteMenu');
  function setOpen(on) {
    menu.dataset.show = on;
    toggle.setAttribute('aria-expanded',String(on));
    toggle.setAttribute('aria-label',on?'收起菜单':'打开菜单');
  }
  toggle.onclick = () => setOpen(toggle.getAttribute('aria-expanded') !== 'true');
  document.addEventListener('click',event=>{if (!toggle.contains(event.target)) setOpen(false)});
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&menu.dataset.show==='true'){setOpen(false);toggle.focus()}});
  header.addEventListener('focusout',event=>{if(event.relatedTarget && !header.contains(event.relatedTarget)) setOpen(false)});
  const appearance = header.querySelector('#appearance');
  function applyTheme(value){
    const dark = value==='dark';
    document.documentElement.dataset.theme = dark?'dark':'light';
    const meta = document.querySelector('meta[name=theme-color]');
    if(meta) meta.content = dark?'#091a39':'#f8f8f2';
    appearance.title=dark?'切换至浅色':'切换至深色';
    appearance.setAttribute('aria-label',appearance.title);
  }
  try {applyTheme(localStorage.getItem('boaty-tide-theme'))}catch{applyTheme('light')}
  appearance.onclick = () => {
    const next = document.documentElement.dataset.theme==='dark'?'light':'dark';
    applyTheme(next);
    try{localStorage.setItem('boaty-tide-theme',next)}catch{}
  };

  // Keep one source of truth for form and script updates. The original select
  // also remains the fallback when JavaScript is unavailable.
  window.tideSelect = function enhance(select) {
    const shell=document.createElement('div'),control=document.createElement('button'),list=document.createElement('div');
    const title=document.createElement('span');
    shell.className='choice'; list.id=select.id+'List';list.className='choice-menu';
    select.after(shell);shell.append(select,control,list);select.hidden=true;
    control.type='button';control.id=select.id+'Button';control.className='choice-button';
    control.setAttribute('role','combobox');control.setAttribute('aria-controls',list.id);
    control.setAttribute('aria-haspopup','listbox');control.setAttribute('aria-expanded','false');
    control.setAttribute('aria-label', select.getAttribute('aria-label'));
    control.append(title);list.setAttribute('role','listbox');list.hidden=true;
    list.setAttribute('aria-label',select.getAttribute('aria-label'));
    let at=0,query='',timer,lastGroup;
    const entries=[...select.options].map((option,i)=>{
      const group=option.parentElement.label;
      if(group && group!==lastGroup){
        const h=document.createElement('strong');h.textContent=group;h.setAttribute('role','presentation');list.append(h);lastGroup=group;
      }
      const el=document.createElement('div');el.textContent=option.textContent;el.id=list.id+'-'+i;
      el.setAttribute('role','option');el.hidden=option.disabled;el.dataset.key=option.value;
      el.onmousedown=e=>e.preventDefault();el.onclick=()=>commit(i);list.append(el);return el;
    });
    function sync(){
      title.textContent=select.selectedOptions[0]?.textContent||'';
      entries.forEach((el,i)=>el.setAttribute('aria-selected',String(i===select.selectedIndex)));
    }
    function mark(i){
      const node=entries[i];if(!node||node.hidden)return;
      entries[at].classList.remove('cursor');at=i;node.classList.add('cursor');control.setAttribute('aria-activedescendant',node.id);
      const top=node.offsetTop,bottom=top+node.offsetHeight;
      if(top<list.scrollTop)list.scrollTop=top;
      else if(bottom>list.scrollTop+list.clientHeight)list.scrollTop=bottom-list.clientHeight;
    }
    function open(on){
      list.hidden=!on;control.setAttribute('aria-expanded',String(on));
      if(!on){control.removeAttribute('aria-activedescendant');return}
      const box=control.getBoundingClientRect(),below=innerHeight-box.bottom,above=box.top;
      const up=below<Math.min(300,above);
      shell.classList.toggle('above',up);list.style.maxHeight=Math.max(90,Math.min(380,(up?above:below)-18))+'px';
      mark(entries[select.selectedIndex]?.hidden?0:select.selectedIndex);
    }
    function commit(i){
      select.selectedIndex=i;sync();open(false);control.focus({preventScroll:true});
      select.dispatchEvent(new Event('change',{bubbles:true}));
    }
    control.onclick=()=>open(list.hidden);
    control.onkeydown=e=>{
      if(e.ctrlKey||e.metaKey)return;
      if(e.key==='Tab'||e.key==='Escape'){if(!list.hidden)open(false);return}
      if([' ','Enter'].includes(e.key)){e.preventDefault();list.hidden?open(true):commit(at);return}
      const skips={ArrowDown:1,ArrowUp:-1,PageDown:6,PageUp:-6};
      if(e.key in skips||e.key==='Home'||e.key==='End'){
        e.preventDefault();if(list.hidden)open(true);
        let to=e.key==='Home'?0:e.key==='End'?entries.length-1:Math.max(0,Math.min(entries.length-1,at+skips[e.key]));
        while(to>0&&entries[to].hidden)to--;mark(to);return;
      }
      if(e.key.length===1){
        if(list.hidden)open(true);query+=e.key.toLowerCase();clearTimeout(timer);timer=setTimeout(()=>{query=''},800);
        mark(entries.findIndex(x=>!x.hidden&&x.textContent.toLowerCase().includes(query)));
      }
    };
    document.addEventListener('pointerdown',e=>{if(!list.hidden&&!shell.contains(e.target))open(false)});
    document.addEventListener('focusin',e=>{if(!list.hidden&&!shell.contains(e.target))open(false)});
    window.addEventListener('resize',()=>{if(!list.hidden)open(false)});
    select.addEventListener('change',sync);sync();return sync;
  };
})();
