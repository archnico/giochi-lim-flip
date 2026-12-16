/* Runs inside the page (Chromium 63 compatible). Reports layout defects of what a child can touch. */
(function (options) {
  var W = window.innerWidth, H = window.innerHeight, min = options.min;
  function shown(el) {
    var r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    for (var n = el; n && n.nodeType === 1; n = n.parentNode) {
      var s = getComputedStyle(n);
      if (s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) === 0) return false;
      if (n.tagName === 'DETAILS' && !n.open && el.tagName !== 'SUMMARY') return false;
    }
    return true;
  }
  function name(el) {
    return (el.id ? '#' + el.id : '') + (el.getAttribute('class') ? '.' + String(el.getAttribute('class')).split(' ').join('.') : '') ||
      el.tagName.toLowerCase() + ':' + (el.getAttribute('aria-label') || el.textContent).trim().slice(0, 18);
  }
  function scrollableAncestor(el) {
    for (var n = el.parentNode; n && n.nodeType === 1 && n !== document.documentElement; n = n.parentNode) {
      var s = getComputedStyle(n);
      if (/(auto|scroll)/.test(s.overflowY) && n.scrollHeight > n.clientHeight + 2) return n;
    }
    return null;
  }
  var hidden = function (e) { return getComputedStyle(e).overflowY === 'hidden'; };
  var pageScrolls = !hidden(document.documentElement) && !hidden(document.body) && document.documentElement.scrollHeight > H + 2;
  var selector = 'button,a[href],summary,[role="button"],input,select';
  var all = Array.prototype.slice.call(document.querySelectorAll(selector)).filter(shown);
  var defects = [], targets = [], reachable = 0;
  function fixed(e) { for (var n = e; n && n.nodeType === 1; n = n.parentNode) if (getComputedStyle(n).position === 'fixed') return true; return false; }
  function panel(e) { for (var n = e; n && n.nodeType === 1; n = n.parentNode) if (n.id === 'teacherTools' || n.classList.contains('teacher-panel')) return true; return false; }
  function add(kind, el, info) { defects.push(kind + ' ' + name(el) + (info ? ' ' + info : '')); }
  all.forEach(function (el) {
    var r = el.getBoundingClientRect(), scroll = scrollableAncestor(el);
    var link = el.tagName === 'A' && getComputedStyle(el).display === 'inline';
    if (scroll && (r.bottom > scroll.getBoundingClientRect().bottom + 1 || r.top < scroll.getBoundingClientRect().top - 1)) { reachable++; return; } // by scrolling
    if (link) r = el.getClientRects()[0] || r;
    var below = pageScrolls && r.left >= -1 && r.right <= W + 1 && r.bottom > H + 1; // reachable by scrolling the page
    if (below) { reachable++; return; }
    if (r.left < -1 || r.right > W + 1 || r.top < -1 || r.bottom > H + 1) {
      add('FUORI', el, [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)].join(',') + ' viewport ' + W + 'x' + H);
      return;
    }
    if (!link && (r.width < min - .5 || r.height < min - .5) && !options.smallOk) add('PICCOLO', el, Math.round(r.width) + 'x' + Math.round(r.height) + ' < ' + min);
    var disabled = el.disabled || getComputedStyle(el).pointerEvents === 'none' || (el.ownerSVGElement && el.getAttribute('aria-hidden') === 'true');
    if (!disabled) {
      var points = [[.5, .5]];
      if (!el.ownerSVGElement && !link) points.push([.5, .12], [.5, .88], [.12, .5], [.88, .5]);
      var hidden = points.filter(function (p) {
        var hit = document.elementFromPoint(r.left + r.width * p[0], r.top + r.height * p[1]);
        return !(hit && (hit === el || el.contains(hit)));
      });
      if (hidden.length) {
        var by = document.elementFromPoint(r.left + r.width * hidden[0][0], r.top + r.height * hidden[0][1]);
        if (!(by && panel(by) && !panel(el)) && !(pageScrolls && (!by || fixed(by)))) add('COPERTO', el, hidden.length + '/' + points.length + ' da ' + (by ? name(by) : 'niente'));
      }
    }
    targets.push({ el: el, r: r });
  });
  for (var i = 0; i < targets.length; i++) for (var j = i + 1; j < targets.length; j++) {
    var a = targets[i], b = targets[j];
    if (a.el.contains(b.el) || b.el.contains(a.el) || a.el.ownerSVGElement || b.el.ownerSVGElement) continue;
    var ox = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left), oy = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
    if (panel(a.el) !== panel(b.el)) continue; // an open adult panel floats above the game
    if (ox > 2 && oy > 2) { add('SOVRAPPOSTI', a.el, 'con ' + name(b.el) + ' ' + Math.round(ox) + 'x' + Math.round(oy)); continue; }
    if (options.spacing && a.el.parentNode === b.el.parentNode && !a.el.classList.contains('sq')) {
      var gap = Math.max(-ox, -oy);
      if (gap < 3 && (ox > 8 || oy > 8)) add('ATTACCATI', a.el, 'a ' + name(b.el) + ' spazio ' + Math.round(gap) + 'px');
    }
  }
  Array.prototype.forEach.call(document.images, function (img) {
    if (shown(img) && (!img.complete || !img.naturalWidth)) add('IMMAGINE', img, img.getAttribute('src'));
    if (shown(img)) {
      var r = img.getBoundingClientRect();
      if ((r.right > W + 2 || r.bottom > H + 2 && !pageScrolls || r.left < -2) && !scrollableAncestor(img)) add('IMMAGINE-FUORI', img, img.getAttribute('src').split('/').pop());
    }
  });
  var root = document.documentElement;
  if (root.scrollWidth > W + 2 || document.body.scrollWidth > W + 2) defects.push('SCORRE-ORIZZONTALE ' + Math.max(root.scrollWidth, document.body.scrollWidth) + ' > ' + W);
  return { defects: defects, targets: targets.length + reachable };
})
