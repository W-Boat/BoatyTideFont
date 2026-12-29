() => {
  const book = document.querySelector('.book');
  const text = {}, overflow = [];
  const walker = document.createTreeWalker(book, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const n = walker.currentNode;
    const wt = getComputedStyle(n.parentElement).fontWeight;
    text[wt] ??= new Set('0123456789 ');
    for (const ch of n.data.replace(/[\r\n\t]/g, '')) text[wt].add(ch);
  }
  for (const weight in text) text[weight] = [...text[weight]].join('');

  const pages = [...book.querySelectorAll('.page')].map((p, i) => {
    const bounds = p.getBoundingClientRect();
    for (const n of p.querySelectorAll('p,h1,h2,h3,b,div,span,a,figure,figcaption,strong,small,article')) {
      if (n.closest('.bleed')) continue;
      const r = n.getBoundingClientRect();
      if ((n.clientWidth && n.scrollWidth > n.clientWidth + 2) || r.left < bounds.left-1 ||
          r.right > bounds.right+1 || r.top < bounds.top-2 || r.bottom > bounds.bottom+2) {
        overflow.push([i+1, n.tagName, n.className, n.textContent.trim().slice(0, 30), r.toJSON()]);
      }
    }
    // The cover, page headings and sample ticket link back to the index in print.
    const title = p.querySelector('.ticket') || p.querySelector('h1,.contents-title,.main-title,.reading-left h2,.backtitle,.reverse h2');
    const from = title.getBoundingClientRect();
    const to = (p.querySelector('.reverse article+article h2') || title).getBoundingClientRect();
    return {title:p.dataset.title, link:[from.left-bounds.left, from.top-bounds.top,
                                       to.right-bounds.left, from.bottom-bounds.top]};
  });
  return {pages, overflow, text, html:book.innerHTML};
}
