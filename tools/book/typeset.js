const styles=[
 [300,'细体','Light','@@PATHFF0C_300@@'],
 [400,'常规','Regular','@@PATHFF0C_400@@'],
 [500,'中等','Medium','@@PATHFF0C_500@@'],
 [600,'半粗','SemiBold','@@PATHFF0C_600@@'],
 [700,'粗体','Bold','@@PATHFF0C_700@@']
];
const opposite=document.querySelector('.reverse article+article');
for(const line of document.querySelectorAll('.reverse article:first-child :is(h3,p)'))opposite.append(line.cloneNode(true));
// Give each region's glyph its own origin, independent of text-run rounding in print.
for(const row of document.querySelectorAll('.local-forms b')){
 row.replaceChildren(...Array.from(row.textContent,ch=>{
  const cell=document.createElement('span');cell.textContent=ch;return cell;
 }));
}
const extensions=/* GROUPS */{};
for(const [letter,chars] of Object.entries(extensions)){
 const count=[...chars].length;
 document.querySelector('.extensions').insertAdjacentHTML('beforeend',`<article class="${count<=18?'short':''}"><h3 aria-label="扩展 ${letter}，${count} 字">${letter}<small>${count}</small></h3><p>${chars}</p></article>`);
}
const fish=[...'鲈䲠𩽾𩾌𫚭𬶋'],matrix=document.querySelector('.radicals');
matrix.innerHTML='<div></div>'+fish.map(c=>{
 const ext=Object.keys(extensions).find(k=>extensions[k].includes(c));
 return `<div><b>${ext?'扩展 '+ext:'基本区'}</b>U+${c.codePointAt(0).toString(16).toUpperCase()}</div>`;
}).join('');
for(const figure of document.querySelectorAll('.proofs figure')){
 figure.insertAdjacentHTML('afterend',`<svg class="trim" viewBox="-6 -6 160 117" aria-hidden="true"><path d="M-6 0H-2M0 -6V-2M148 -6V-2M150 0H154M-6 105H-2M0 107V111M148 107V111M150 105H154"/></svg>`);
}
const hulls={300:'@@PATH821F_300@@',400:'@@PATH821F_400@@',500:'@@PATH821F_500@@',600:'@@PATH821F_600@@',700:'@@PATH821F_700@@'};
// Scan the vector outline at the centres of one-unit intervals. No pixel rasterisation.
const probe=document.createElement('canvas').getContext('2d');
for(const [index,fig] of [...document.querySelectorAll('.drawing figure')].entries()){
 const g=fig.querySelector('g'),box=g.querySelector('path').getBBox();
 const x=Math.round(box.x),r=Math.round(box.x+box.width);
 fig.querySelector('figcaption').textContent=`字面宽 ${r-x}`;
 if(index===0){
  g.insertAdjacentHTML('beforeend',`<path class="dimensions" d="M${x} 340V127M${r} 340V127M${x} 161H${r}M${x} 149V173M${r} 149V173"/><circle class="point" cx="${x}" cy="340" r="10"/><circle class="point" cx="${r}" cy="340" r="10"/>`);
  document.querySelector('#sides').textContent=x===1000-r?`左右各留 ${x} 单位`:`左留 ${x}、右留 ${1000-r} 单位`;
 }
}
const thickness=[...document.querySelectorAll('.plate figure')].map((fig,i)=>{
 const outline=new Path2D(fig.querySelector('path[fill]').getAttribute('d'));
 const inside=n=>i===2?probe.isPointInPath(outline,336,n+.5):probe.isPointInPath(outline,n+.5,273);
 let a=i===2?273:110,b=a;
 while(a>0&&inside(a-1))a--;
 while(b<600&&inside(b))b++;
 if(a<=0||b>=600||a>=b)throw Error(`Missing stroke ${i}`);
 fig.querySelector('.dimensions').setAttribute('d',i===2?`M309 ${a}H363M309 ${b}H363M336 ${a}V${b}`:`M${a} 242V304M${b} 242V304M${a} 273H${b}`);
 fig.querySelector('strong').textContent=`${b-a} 单位`;
 return b-a;
});
const diff=thickness[1]-thickness[0];
document.querySelector('#delta').textContent=diff?`，${diff>0?'厚':'薄'} ${Math.abs(diff)} 单位`:'，与闭合圆弧等厚';
function measureFigures(){
 for(const [wt] of styles){
  probe.font=`${wt} 1000px "Tide Book"`;
  const widths=[...'0123456789'].map(c=>Math.round(probe.measureText(c).width));
  if(new Set(widths).size!==1)throw Error(`Proportional digits at ${wt}`);
  if(wt===400||wt===700) document.querySelector(`#num${wt}`).textContent=widths[0];
 }
}
for(const [wt,zh,en,comma] of styles){
 matrix.insertAdjacentHTML('beforeend',`<span>${wt}　${zh}</span>`+fish.map(c=>`<strong style="font-weight:${wt}">${c}</strong>`).join(''));
 const hull=hulls[wt],outline=new Path2D(hull),ink=y=>probe.isPointInPath(outline,620,y+.5);
 let lo=510,hi=510;
 while(lo>0&&!ink(lo-1))lo--;
 while(hi<880&&!ink(hi))hi++;
 if(lo<=0||hi>=880||hi<=lo)throw Error(`Missing counter at ${wt}`);
 const sketch=`<g transform="translate(0 880) scale(1 -1)"><path fill="#091c42" d="${hull}"/><path stroke="#cf462d" stroke-width="4" vector-effect="non-scaling-stroke" d="M620 ${lo}V${hi}"/></g>`;
 document.querySelector('.counter-strip').insertAdjacentHTML('beforeend',`<figure><svg viewBox="0 0 1000 1000">${sketch}</svg><svg class="detail" viewBox="332 204 409 322">${sketch}</svg><figcaption>${wt}　${zh}<strong>${hi-lo} 单位</strong></figcaption></figure>`);
 document.querySelector('.weights').insertAdjacentHTML('beforeend',`<div class="weight" style="--wt:${wt}"><div class="style"><b>${wt}　${zh}</b><span>${en}</span></div><div class="phrase">早班船 <em lang="en">Ferry 07:35</em></div></div>`);
 document.querySelector('.hanrows').insertAdjacentHTML('beforeend',`<div class="hanline" style="--wt:${wt}"><span><em>${wt}</em>${zh}</span><b>一人山水舟海琴徽囊矗</b></div>`);
 document.querySelector('.punctrow').insertAdjacentHTML('beforeend',`<figure><svg viewBox="0 0 400 450"><path class="guide" d="M0 310H400"/><path transform="translate(-15 310) scale(1 -1)" d="${comma}" fill="#091c42"/></svg><figcaption>${wt}　${zh}</figcaption></figure>`);
}
const pages=[...document.querySelectorAll('.page')];
let group;
for(const [i,p] of pages.entries()){
 if(i<2)continue;
 group=document.querySelector(`.toc [data-start="${p.id}"]`)||group;
 const no=String(i+1).padStart(2,'0');
 group.insertAdjacentHTML('beforeend',`<a href="#${p.id}"><b>${no}</b><span>${p.dataset.title}</span></a>`);
}
