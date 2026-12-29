(() => {
  'use strict';
  const $=selector=>document.querySelector(selector),all=selector=>[...document.querySelectorAll(selector)];
  const field=$('#editor'), area=$('#typeset'), sample=$('#sample'), updateSample=window.tideSelect(sample);
  const reduced=matchMedia('(prefers-reduced-motion:reduce)');
  const labels={300:'细体',400:'常规',500:'中等',600:'半粗',700:'粗体'};
  const examples={
    harbor:field.defaultValue,
    prose:[
      '上午七点三十五分，渡船进港。码头的石阶还湿着，卖鱼的人用一只空桶压住了报纸。风从防波堤那边吹过来，把报纸的一角掀得啪啪响。',
      '我沿着旧铁轨走到河口。铁轨早就不用了，两根钢条之间长满了细草。到了桥头，脚下忽然一空，枕木的缝隙里露出一条窄窄的河。',
      '两只小䴙䴘在水上，一只扎下去，另一只还在原地打转。我靠着栏杆等，想看它从哪里钻出来。等到身后响起了自行车铃，才发现它早已游过桥，在另一头的芦苇边上理毛。',
      '回程的船票夹在书里，背面印着一张小地图。岛的轮廓像一片叶子，刚才走过的路，拇指一按就盖住了。',
      '下午四点，潮水涨到第二级石阶。卖鱼的人收了摊，空桶倒扣在小推车上。那张报纸叠得方方正正，塞在车把和铃铛之间。'
    ].join('\n\n'),
    forms:'骨　直　漢　令\n葛　海　辻　刃',
    kana:'「潮が満ちたよ。」\n小さなヨットが、\nゆっくり港を出た。\nコーヒーが冷めた。',
    hiragana:'あ　か　ふ　し　れ　ん\nしおかぜにふかれて、\nふねがゆっくりすすむ。',
    corners:'ロ　コ　ヨ　エ　ニ\nヨット　ニット　エプロン\nコーヒーとクロワッサン',
    strokes:'シ　ツ　ソ　ン\nシャツ　レモン　ソーダ\nソファに白いシャツ。',
    ferry:'フェリーの窓から、\n白い波が見えた。\nやがて、島の灯りが\n一つずつともった。',
    variants:'葛\u{E0100} 葛\u{E0101}　辻\u{E0100} 辻\u{E0101}\n神\u{E0100} 神\u{E0101}　邊\u{E0100} 邊\u{E0101}\n𠮷野　髙橋　山﨑',
    latin:'ocean  office  vessel\n0O  1Il  5S  8B　07:35　¥128.00',
    marks:'「今天有船吗？」\n她说：“有，等潮水上来。”',
    signs:'← ↑ → ↓　Ⅰ Ⅱ Ⅲ Ⅳ\n≠ ≈ ≒ ∼ ≤ ≥　∑ ∫ √ ∞\n☀ ☁ ☂ ☏　♩ ♪ ♫ ♬',
    world:'Ταξίδι　Жемчуг　あけぼの\nÉté à la mer　Tiếng Việt',
    fish:'㘎　䶮　䴙䴘　䴔䴖\n𠅤　𣲗　𪟝　𫞩　𬺓',
    dense:'海潮　晨雾　预警\n容器　输赢　温馨\n露　馨　麠　靐　龘',
    logo:'boatylab'
  };
  const shortJapanese=['hiragana','corners','strokes'];
  const controls=['weight','grade','size','leading','tracking'];
  function codepoints(ranges){
    const result=new Set();
    for(const [start,end] of ranges)for(let u=start;u<=end;u++)result.add(u);
    return result;
  }
  const known=codepoints(window.tideCoverage),selectors=new Map();
  for(const [vs,ranges] of Object.entries(window.tideSelectors||{}))selectors.set(+vs,codepoints(ranges));
  const isSelector=cp=>(cp>=0xfe00&&cp<=0xfe0f)||(cp>=0xe0100&&cp<=0xe01ef);
  const setPressed=(button,on)=>button.setAttribute('aria-pressed',String(on));
  const enabled=el=>el.getAttribute('aria-pressed')==='true';
  const sail=$('#sail');
  const japanese=$('#japanese'),vertical=$('#vertical');
  function setLayout(ja,upright){
    area.lang=ja?'ja':'zh-Hans';area.classList.toggle('vertical',upright);
    setPressed(japanese,ja);setPressed(vertical,upright);
  }
  function setSail(on){
    setPressed(sail,on);
    sail.textContent=on?'还原字母 a':'换成帆船';
    area.style.setProperty('--ss',Number(on));
  }
  const signed=v=>(v>0?'+':'')+v;
  function defaultSize(){
    // Read the actual comparison column, including the stacked mobile layout.
    const target=area.querySelector(':is(#weightView,#gradeView):not([hidden]) p')||field;
    const style=getComputedStyle(target);
    const width=target.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight);
    if(sample.value==='kana'||sample.value==='ferry')return Math.max(20,Math.floor(Math.min(56,innerHeight*.046,width/6.4)));
    const fit=(limit,columns)=>Math.max(15,Math.min(limit,Math.floor(width/columns)));
    if(shortJapanese.includes(sample.value)){
      const limit=parseFloat(style.maxHeight)-parseFloat(style.paddingTop)-parseFloat(style.paddingBottom);
      return fit(Number.isFinite(limit)?Math.min(72,Math.floor((limit-4)/(3*1.55))):72,12.25);
    }
    if(sample.value==='logo')return fit(132,5.5);
    if(sample.value==='harbor')return fit(84,innerWidth<=720?14.25:16);
    return fit(76,15);
  }
  function fitSample(){if(!customSize)$('#size').value=defaultSize();tune()}
  let noteTimer,draft=null,missing=new Map(),lastLoad=0,engaged=false,customSize=false;
  const status=$('#toast');
  function tell(message){
    clearTimeout(noteTimer);status.textContent=message;status.classList.add('show');
    noteTimer=setTimeout(()=>status.classList.remove('show'),2100);
  }
  function settle(el){
    if(reduced.matches||!el.animate)return;
    el.getAnimations().forEach(a=>{if(a.id==='typeset')a.cancel()});
    el.animate([{opacity:.63,transform:'translateY(3px)'},{opacity:1,transform:'none'}],{id:'typeset',duration:185,easing:'ease-out'});
  }
  async function copy(text,message){
    if(!text)return;
    try{await navigator.clipboard.writeText(text)}catch{
      const node=document.createElement('textarea'),prior=document.activeElement;
      node.className='visually-hidden';node.value=text;node.readOnly=true;document.body.append(node);
      node.focus({preventScroll:true});node.select();let ok=false;
      try{ok=document.execCommand('copy')}catch{}node.remove();prior?.focus({preventScroll:true});
      if(!ok){window.prompt('复制文字',text);return}
    }
    tell(message);
  }
  function tune(){
    const [weight,grade,size,leading,tracking]=controls.map(k=>Number($('#'+k).value));
    const values=[weight,grade,size+'px',leading,tracking/100+'em'];
    const outputs=[labels[weight]+' '+weight,signed(grade),size+' px',leading.toFixed(2),signed(tracking)+'%'];
    controls.forEach((key,i)=>{
      const slider=$('#'+key);
      slider.style.setProperty('--pos',(slider.value-slider.min)/(slider.max-slider.min)*100+'%');
      area.style.setProperty('--'+key,values[i]);$('#'+key+'Out').value=outputs[i];
      slider.setAttribute('aria-valuetext',outputs[i]);
    });
  }
  function startLoading(){
    engaged=true;area.classList.add('engaged');
    const id=++lastLoad,mode=area.dataset.mode,loading=$('#loading');
    const fonts=mode==='grade'?['400 24px "Tide Grade"']:(mode==='weights'?Object.keys(labels):[$('#weight').value]).map(w=>w+' 24px Tide');
    loading.hidden=true;
    const message=setTimeout(()=>{if(lastLoad===id){loading.textContent='正在载入字形…';loading.hidden=false}},380);
    Promise.all(fonts.map(async name=>{
      const faces=await document.fonts.load(name,'舟');
      if(!faces.length)throw Error('Missing font face: '+name);
    })).then(()=>{
      if(id===lastLoad)loading.hidden=true;
    },()=>{if(id===lastLoad){loading.textContent='字体未能载入，当前由系统字体代显。请重新载入页面。';loading.hidden=false}}).finally(()=>clearTimeout(message));
  }
  function focusMissing(offset,char){
    field.focus({preventScroll:true});field.setSelectionRange(offset,offset+char.length);
    const upright=getComputedStyle(field).writingMode==='vertical-rl';
    if(upright?field.scrollWidth>field.clientWidth:field.scrollHeight>field.clientHeight){
      const probe=field.cloneNode();probe.removeAttribute('id');probe.className='measure-text';
      const style=getComputedStyle(field);
      for(const key of ['font','fontWeight','fontSize','fontFamily','lineHeight','letterSpacing','whiteSpace','padding','overflowWrap','tabSize','fontFeatureSettings'])probe.style[key]=style[key];
      Object.assign(probe.style,{position:'fixed',top:'0',left:'0',writingMode:style.writingMode,visibility:'hidden',overflow:'hidden',
        height:upright?field.clientHeight+'px':'0',width:upright?'0':field.clientWidth+'px'});
      probe.value=field.value.slice(0,offset+char.length);area.append(probe);
      if(upright)field.scrollLeft=-probe.scrollWidth+parseFloat(style.paddingLeft)+(parseFloat(style.lineHeight)+field.clientWidth)/2;
      else field.scrollTop=probe.scrollHeight-parseFloat(style.paddingBottom)-(parseFloat(style.lineHeight)+field.clientHeight)/2;
      probe.remove();
    }
    field.scrollIntoView({block:'nearest'});
  }
  function missingButtons(limit=8){
    const list=$('#missing');list.replaceChildren();
    list.hidden=$('#copyMissing').hidden=!missing.size;
    for(const [char,offset] of missing){
      const b=document.createElement('button');
      if(list.childElementCount===limit){b.textContent=`显示全部 ${missing.size} 种`;b.onclick=()=>missingButtons(Infinity);list.append(b);break}
      const glyph=document.createElement('bdi'),cp=Array.from(char,c=>'U+'+c.codePointAt(0).toString(16).toUpperCase().padStart(4,'0')).join(' ');
      glyph.textContent=char;b.append(glyph,' '+cp);b.title='定位 '+cp;b.onclick=()=>focusMissing(offset,char);list.append(b);
    }
  }
  function update(){
    const text=field.value;
    field.rows=shortJapanese.includes(sample.value)?3:2;
    let length=0,variants=0;missing=new Map();
    // A variation selector belongs to its immediate base. Textarea offsets use UTF-16.
    for(let offset=0;offset<text.length;){
      const start=offset,cp=text.codePointAt(offset),ch=String.fromCodePoint(cp);
      offset+=ch.length;
      if(/\s/u.test(ch))continue;
      length++;
      let covered=known.has(cp);
      const vs=text.codePointAt(offset);
      if(!isSelector(cp)&&isSelector(vs)){
        offset+=String.fromCodePoint(vs).length;
        covered=covered&&selectors.get(vs)?.has(cp);
        if(covered)variants++;
      }
      if(!covered){
        const item=text.slice(start,offset);
        if(!missing.has(item))missing.set(item,start);
      }
    }
    const summary=[`${length.toLocaleString('en-US')} 字符`];
    if(variants)summary.push(`含 ${variants} 个已收变体序列`);
    if(length)summary.push(missing.size?`${missing.size} 种未收录，可能由系统代显`:'全部收录');
    $('#summary').textContent=summary.join('　');
    missingButtons();$('#clear').disabled=$('#copy').disabled=!text;
    // ss01 only affects the first a in the standalone boatylab wordmark.
    sail.hidden=!/(?:^|[^\p{Script=Latin}\p{Script=Greek}\p{Script=Cyrillic}\d_\u02c6-\u02cb\u02dc\u0300-\u036f])[Bb]oaty[Ll]ab(?![\p{Script=Latin}\p{Script=Greek}\p{Script=Cyrillic}\d_\u02c6-\u02cb\u02dc\u0300-\u036f])/u.test(text);
    if(sail.hidden&&enabled(sail))setSail(false);
    $('#resume').hidden=!draft||(sample.value==='own'&&Boolean(text));
    if(area.dataset.mode==='weights')all('#weightView p').forEach(p=>p.textContent=text);
    if(area.dataset.mode==='grade')all('#gradeView p').forEach(p=>p.textContent=text);
    updateSample();
  }
  function mode(next,animate=true){
    area.dataset.mode=next;
    all('button[data-mode]').forEach(b=>setPressed(b,b.dataset.mode===next));
    $('#weightView').hidden=next!=='weights';$('#faceSelect').hidden=next!=='text';
    $('#gradeView').hidden=$('#gradeSelect').hidden=$('#gradeNote').hidden=next!=='grade';
    fitSample();update();if(engaged||next!=='text')startLoading();
    if(animate)settle(area);
  }
  for(const [weight,label] of Object.entries(labels)){
    const row=document.createElement('div'),tag=document.createElement('button'),line=document.createElement('p');
    tag.textContent=weight;tag.title=`用${label}试排`;
    tag.onclick=()=>{$('#weight').value=weight;mode('text');$('#try').scrollIntoView();field.focus({preventScroll:true})};
    row.dataset.face=weight;row.append(tag,line);$('#weightView').append(row);
  }
  function snapshot(){return {text:field.value,sample:sample.value,params:controls.map(k=>$('#'+k).value),mode:area.dataset.mode,
    sail:enabled(sail),ja:enabled(japanese),vertical:enabled(vertical),scroll:field.scrollTop,left:field.scrollLeft}}
  function restore(s){
    field.value=s.text;sample.value=s.sample;
    controls.forEach((k,i)=>$('#'+k).value=s.params[i]);setSail(s.sail);
    setLayout(!!s.ja,!!s.vertical);mode(s.mode,false);field.scrollTop=s.scroll;field.scrollLeft=s.left||0;
  }
  let own=false;
  function remember(){if(own&&field.value){draft=snapshot();draft.sample='own'}}
  function example(key){
    own=false;sample.value=key;field.value=examples[key];
    const upright=key==='kana'||key==='ferry';
    setLayout(upright||key==='variants'||shortJapanese.includes(key),upright);
    field.scrollTop=field.scrollLeft=0;
    setSail(key==='logo');
    if(key==='prose')bodyStyle();
    else{$('#size').value=defaultSize();$('#leading').value=1.55;$('#tracking').value=0;customSize=false}
    tune();update();settle(area);
  }
  function bodyStyle(){
    $('#weight').value=400;$('#size').value=Math.min(27,Math.max(18,Math.round(innerWidth/52)));
    $('#leading').value=1.8;$('#tracking').value=0;customSize=true;tune();if(engaged)startLoading();
  }
  function reset(){
    remember();$('#weight').value=400;$('#grade').value=0;setSail(false);
    if(area.dataset.mode==='grade'){
      customSize=false;$('#tracking').value=0;$('#leading').value=1.55;fitSample();return;
    }
    example('harbor');if(engaged)startLoading();
  }
  all('button[data-mode]').forEach(b=>b.onclick=()=>{if(b.dataset.mode!==area.dataset.mode)mode(b.dataset.mode)});
  all('.lineup a').forEach(a=>a.addEventListener('click',()=>{$('#weight').value=a.dataset.face;mode('text');startLoading()}));
  controls.forEach(k=>$('#'+k).oninput=()=>{if(k==='size')customSize=true;tune();if(k==='weight'||!engaged)startLoading()});
  field.addEventListener('focus',()=>{if(!engaged)startLoading()});
  field.addEventListener('input',()=>{own=true;sample.value='own';if(!engaged)startLoading();update()});
  sample.onchange=()=>{const key=sample.value;remember();if(!engaged)startLoading();example(key)};
  sail.onclick=()=>setSail(!enabled(sail));
  japanese.onclick=()=>setLayout(!enabled(japanese),enabled(vertical));
  vertical.onclick=()=>setLayout(enabled(japanese),!enabled(vertical));
  $('#bodySize').onclick=bodyStyle;$('#reset').onclick=reset;
  $('#clear').onclick=()=>{remember();field.value='';own=true;sample.value='own';update();field.focus()};
  $('#resume').onclick=()=>{if(draft){own=true;customSize=true;restore(draft)}};
  $('#copy').onclick=()=>copy(field.value,'已复制文字');
  $('#copyMissing').onclick=()=>copy([...missing.keys()].join(''),'已复制缺字');
  // Keep local writing in the same browser tab. Do not persist it across sessions.
  window.addEventListener('pagehide',()=>{
    try{sessionStorage.setItem('tide-composition',JSON.stringify({current:snapshot(),draft,own,customSize}))}catch{}
  });
  let state;try{state=JSON.parse(sessionStorage.getItem('tide-composition'))}catch{}
  if(state?.current?.params?.length===5){
    draft=state.draft;own=state.own;customSize=state.customSize;
    if(state.current.sample!=='harbor'||state.current.mode!=='text')engaged=true;
    restore(state.current);
  }else reset();
  const observe=new IntersectionObserver(([e])=>{if(e.isIntersecting){if(!engaged)startLoading();observe.disconnect()}},{rootMargin:'180px'});
  observe.observe(area);
  function handleFragment(){
    if(location.hash==='#grade'){
      mode('grade');$('#try').scrollIntoView({block:'start'});
    }else if(location.hash==='#weights'){
      mode('weights');$('#try').scrollIntoView({block:'start'});
    }
  }
  window.addEventListener('hashchange',handleFragment);handleFragment();
  window.addEventListener('resize',fitSample);

  const display=$('#wordDisplay'),toggle=$('#featureToggle');
  const demos={
    arcs:['ocean','英文的弧线接近正圆，上下两端略细。圆弧稍稍越过参考线，排成一行时看起来一样高。','显示参考线','隐藏参考线'],
    sail:['boatylab','打开样式集 01（ss01），boatylab 的第一个 a 就变成一艘帆船。试排时复制出来仍是字母 a。想单独用这艘船，可以复制帆船字符 U+E000。','换成帆船','还原字母 a'],
    time:['07:35','同一字重的十个数字等宽，可以逐行对齐。开启 calt 后，数字之间的冒号会抬高一点，落在数字的中间。','开启时间冒号','关闭时间冒号'],
    marks:['「潮汐」《听海》','后引号和前书名号各带半格空白。开启字距调整，两个标点就会相互靠近。','收紧标点','还原字距'],
    tones:['ā á ǎ à','声调落在字母上方。把声调从 a 移到 ü，两个圆点和上面的声调之间仍然留有空隙。','换成 ü','换成 a']
  };
  const switches={arcs:false,sail:true,time:true,marks:true,tones:false};
  function baseline(){
    if(display.dataset.feature!=='arcs')return;
    const probe=display.querySelector('i');
    display.style.setProperty('--base',probe.getBoundingClientRect().top-display.getBoundingClientRect().top+'px');
  }
  function renderFeature(key,animate=true){
    const [text,desc,offText,onText]=demos[key],on=switches[key];
    all('[data-example]').forEach(b=>setPressed(b,b.dataset.example===key));
    display.dataset.feature=key;display.lang=key==='marks'?'zh-CN':'en';
    const span=document.createElement('span'),probe=document.createElement('i');
    probe.style.cssText='display:inline-block;width:0;height:0;vertical-align:baseline';
    span.textContent=key==='tones'&&on?'ǖ ǘ ǚ ǜ':text;span.append(probe);display.replaceChildren(span);
    display.style.fontKerning=key==='marks'&&!on?'none':'normal';
    display.style.fontFeatureSettings=key==='time'?`"calt" ${+on}`:`"ss01" ${+(key==='sail'&&on)}`;
    display.classList.toggle('guided',key==='arcs'&&on);
    $('#explain').textContent=desc;setPressed(toggle,on);toggle.textContent=on?onText:offText;
    $('#sailCopy').hidden=$('#logoCopy').hidden=key!=='sail';
    baseline();if(animate)settle(span);
  }
  all('[data-example]').forEach(b=>b.onclick=()=>renderFeature(b.dataset.example));
  toggle.onclick=()=>{const key=display.dataset.feature;switches[key]=!switches[key];renderFeature(key,key!=='arcs')};
  $('#sailCopy').onclick=()=>copy('\ue000','已复制帆船 U+E000');
  $('#logoCopy').onclick=()=>copy('bo\ue000tylab','已复制带帆船的字标');
  renderFeature('arcs',false);new ResizeObserver(baseline).observe(display);document.fonts.ready.then(baseline);
})();
