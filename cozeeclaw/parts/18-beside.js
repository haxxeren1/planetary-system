/* Cozeeclaw page · part 18 · Beside the chat: the panel that opens next to a chat, where the prototype usually is.
   The files in this folder are joined in name order into ONE script (the helper serves it as /cozeeclaw/page.js). Together they are the body of a single function,
   so a name made in one part can be used in any other, and the order of the files matters. Edit the part that owns what you are changing.
   ---- What it shows, as tabs along its top:
   · Prototype  only beside a prototype. Choosing it folds the panel down to just its row of tabs, and the prototype sits under that row (it is moved down by --tabs, see page.css and fitBp in part 9).
   · Files      this chat's shelf: the pages it made (the ```view blocks in its replies, part 10) and the links she opened from it (kept on the chat as "links", saved by the helper).
   · one tab per page or link she has opened from this chat since the page loaded.
   A link is a real website, and most (Figma, Google and others) refuse to be shown inside another page. So a link only opens here in the Mac app, which lays a real
   browser view of its own exactly over the empty slot (#sslot), the way it does for Figma (part 3; "link" messages, Meadow.swift). In a plain browser a link opens in a new tab as before.
   ?sideweb=1 shows links in a plain frame instead, for checking the panel in a hidden browser. */
  const SIDE = { by: {}, th: null, n: 0, sent: '', t: 0 }, sideEl = $('sidev'), sideIf = sideEl.querySelector('iframe'), SIDE_WEB = NATIVE || q.get('sideweb') === '1';
  const sideOf = th => SIDE.by[th] || (SIDE.by[th] = { tabs: [], cur: 'proto' });
  /* each chat's tabs are kept through a page reload (her ask, 8 Dec 2026: reopening a chat sometimes showed no panel). They used to live only while the page was
     loaded, and the page reloads more than it seems: switching worlds, bringing work in from the other computer, a helper restart, Cmd+R. Kept per project in
     localStorage; a tab keeps its id, so the Mac app's browser view for a link (still alive after a reload) is the same page, not a fresh load. */
  const SIDE_KEY = 'cozy-side-' + PK;
  try { const was = JSON.parse(localStorage.getItem(SIDE_KEY) || '{}') || {};
    for (const th in was) { const o = was[th], tabs = (o && Array.isArray(o.tabs) ? o.tabs : []).filter(t => t && /^s\d+$/.test(t.id) && (t.kind === 'file' ? t.path : t.kind === 'link' && SIDE_WEB && t.url));
      if (!tabs.length) continue; SIDE.by[th] = { tabs, cur: o.cur || '' }; tabs.forEach(t => { SIDE.n = Math.max(SIDE.n, +t.id.slice(1)); }); } } catch (e) {}
  function sideSave() { const out = {}; for (const th in SIDE.by) { let gone = false; try { gone = th !== 'frog' && !th.includes('|') && !chatOf(th); } catch (e) {} if (gone) continue;
      const o = SIDE.by[th], tabs = o.tabs.filter(t => t.kind === 'file' || t.kind === 'link').map(t => ({ id: t.id, kind: t.kind, title: t.title, path: t.path, url: t.url, at: t.at })); if (tabs.length) out[th] = { tabs, cur: o.cur }; }
    try { Object.keys(out).length ? localStorage.setItem(SIDE_KEY, JSON.stringify(out)) : localStorage.removeItem(SIDE_KEY); } catch (e) {} }
  const hostOf = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return u; } };
  /* a chat's shelf: the pages it made, then the links opened from it, newest first */
  function shelfOf(c) { if (!c) return []; const out = [], seen = {};
    (c.msgs || []).forEach(m => { if (m[0] === 0) viewsIn(m[1]).forEach(v => { if (!seen[v.path]) { seen[v.path] = 1; out.push({ kind: 'file', title: v.title || 'A page', note: v.note || '', path: v.path }); } }); });
    return out.reverse().concat((c.links || []).map(l => ({ kind: 'link', title: l.t || hostOf(l.u), note: hostOf(l.u), url: l.u })).reverse()); }
  /* ---- Artifacts (her ask, 19 Nov 2026). An artifact is a page a chat made for her to look at. The helper keeps one list of them for the whole project (ARTS, part 2),
     so an artifact stays after its chat starts fresh or is deleted. The top row's Artifacts button lists them all, newest first, each with the chat that made it;
     a chat's Files button (in its header) opens that chat's own Artifacts and Links beside it. ---- */
  const artDay = t => { if (!t) return 'Earlier'; const d = new Date(t * 1000), n = new Date(), day = x => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(), gap = Math.round((day(n) - day(d)) / 864e5); return gap <= 0 ? 'Today' : gap === 1 ? 'Yesterday' : 'Earlier'; };
  const artWhen = t => { const d = new Date(t * 1000), k = artDay(t), gap = (Date.now() - d) / 864e5; return k === 'Today' ? d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : k === 'Yesterday' ? 'Yesterday' : gap < 6 ? d.toLocaleDateString([], { weekday: 'short' }) : d.toLocaleDateString([], { month: 'short', day: 'numeric' }); };
  function chatArts(c) { if (!c) return []; const mine = ARTS.filter(a => a.chat === c.id), have = {}; mine.forEach(a => { have[a.path] = 1; });
    (c.msgs || []).forEach(m => { if (m[0] === 0) viewsIn(m[1]).forEach(v => { if (!have[v.path]) { have[v.path] = 1; mine.unshift({ path: v.path, title: v.title || 'A page', note: v.note || '', chat: c.id, at: Math.round(Date.now() / 1000) }); } }); });      /* one from a reply that only just finished, before the helper has listed it */
    return mine.sort((a, b) => (b.at || 0) - (a.at || 0)); }
  let artsAll = false;
  function renderArts() { const el = $('arts'); if (!el) return; const n = ARTS.length; el.hidden = !n || !LIVE; $('artsn').textContent = n || ''; if (!n) el.classList.remove('open');
    const shown = artsAll ? ARTS : ARTS.slice(0, 12); let last = '';
    $('artsl').innerHTML = shown.map((a, i) => { const k = artDay(a.at), head = k !== last ? `<li class="aday">${k}</li>` : ''; last = k; return head + `<li data-i="${i}" role="button" tabindex="0"><i></i><span><b>${esc(a.title)}</b><small>${esc(a.live ? a.by || 'A chat' : a.by ? a.by + ' (chat deleted)' : 'A chat you deleted')}</small></span><time>${esc(artWhen(a.at))}</time></li>`; }).join('') + (n > shown.length ? `<li class="amore" data-more="1" role="button" tabindex="0">Show ${n - shown.length} older</li>` : '');
    if (typeof sitNext === 'function') sitNext(); filesBtn(); }
  function filesBtn() { const b = $('cfiles'), c = chatOf(thread); if (!b) return; const na = c ? chatArts(c).length : 0; b.textContent = na ? `Artifacts (${na})` : ''; b.dataset.n = na || ''; if (!na) cfm.classList.remove('on'); }      /* named for what it holds, with how many (her note, 19 Nov 2026); a chat with only links says Links */
  /* an artifact picked from the top row opens on its own, filling the space under the top row: just the page, no chat beside it (her note, 19 Nov 2026). × or Esc closes it. */
  const artV = $('artview'); let artOpen = null;
  function openArt(a) { $('arts').classList.remove('open'); artOpen = a; $('artvt').textContent = a.title; $('artvs').textContent = [a.live ? a.by : '', artWhen(a.at)].filter(Boolean).join(' · '); const src = '/f' + encodeURI(a.path), fr = artV.querySelector('iframe'); if (fr.dataset.src !== src) { fr.dataset.src = src; fr.src = src; } artV.classList.add('on'); sideNative(); }
  function closeArt() { if (!artV.classList.contains('on')) return; artV.classList.remove('on'); artOpen = null; sideNative(); }
  $('artvx').onclick = closeArt; addEventListener('keydown', e => { if (e.key === 'Escape' && artV.classList.contains('on')) { closeArt(); e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  $('artsb').onclick = () => { ['next', 'catch', 'away'].forEach(id => $(id) && $(id).classList.remove('open')); artsAll = false; renderArts(); $('arts').classList.toggle('open');  sideNative(); };
  $('artsl').onclick = e => { const li = e.target.closest('li'); if (!li) return; if (li.dataset.more) { artsAll = true; return renderArts(); } const a = ARTS[+li.dataset.i]; if (a && li.dataset.i != null) openArt(a); };
  $('artsl').addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { const li = e.target.closest('li'); if (li) { e.preventDefault(); li.click(); } } });
  addEventListener('pointerdown', e => { if (!$('arts').contains(e.target) && $('arts').classList.contains('open')) { $('arts').classList.remove('open'); sideNative(); } });
  $('cfiles').onclick = e => { e.stopPropagation(); delete sideOf(thread).ftab; filesMenu(); };
  setTimeout(renderArts, 0);
  UI.openArt = openArt; UI.chatArts = chatArts; UI.arts = () => ARTS;      /* for worlds that show a chat's pages themselves (the cosmos) */
  function sideTell(msg) { const k = JSON.stringify(msg); if (!NATIVE || k === SIDE.sent) return; SIDE.sent = k; window.webkit.messageHandlers.meadow.postMessage(msg); }
  /* where the panel sits: beside a prototype it takes the prototype's place exactly; out in the world it fills the wider side of the chat
     (measured from where the chat rests, not where it is mid-slide: a chat still sliding up from below gave a squashed panel for up to 0.4 s, 8 Dec 2026) */
  function placeSide() { if (!sideEl.classList.contains('on')) return; const s = sideEl.style, r = { left: chat.offsetLeft, top: chat.offsetTop, right: chat.offsetLeft + chat.offsetWidth, bottom: chat.offsetTop + chat.offsetHeight }, peek = sideEl.classList.contains('peek');
    if (wb !== null) { s.top = '78px'; s.bottom = peek ? 'auto' : '18px'; s.left = (r.right + 20) + 'px'; s.right = '20px'; }
    else { const onRight = innerWidth - r.right >= r.left; s.top = Math.max(12, r.top) + 'px'; s.bottom = Math.max(12, innerHeight - r.bottom) + 'px'; s.left = (onRight ? r.right + 14 : 14) + 'px'; s.right = (onRight ? 14 : innerWidth - r.left + 14) + 'px'; }
    /* on the Prototype tab the row of tabs and the prototype read as one panel, the same as a page with its tabs (her note, 19 Nov 2026): when the two line up edge to edge, their facing corners go square and there is no gap. A narrower prototype (phone size) keeps its own rounded frame under the bar */
    const fr = frame.getBoundingClientRect(), sr = sideEl.getBoundingClientRect(); B.classList.toggle('peekjoin', peek && wb !== null && Math.abs(fr.left - sr.left) < 3 && Math.abs(fr.right - sr.right) < 3 && Math.abs(fr.top - sr.bottom) < 3);
    sideNative(); }
  /* the Mac app's browser view sits above everything on the page, so it only shows while a link's tab is in front and steps aside while a menu or picture is open over it */
  function sideNative() { const o = SIDE.th && SIDE.by[SIDE.th], tab = o && o.tabs.find(x => x.id === o.cur), r = $('sslot').getBoundingClientRect();
    const on = sideEl.classList.contains('on') && !sideEl.dataset.out && !SIDE.rise && tab && tab.kind === 'link' && r.width > 40 && !document.querySelector('.expmenu.on, #recask.on, #lightbox.on, #cmmenu.on, #proj.open, #away.open, #arts.open, #artview.on, #cfmenu.on, .sqm.on, #markpop.on, #cmenu.on');
    B.classList.toggle('beside', (sideEl.classList.contains('on') && !sideEl.dataset.out) || artV.classList.contains('on'));      /* ANY view open beside a chat (an artifact, a page, a link), or an artifact opened from the top row: the world behind freezes and blurs exactly as behind a prototype, and the top-left buttons blur with it (her asks, 30 Nov 2026: recordings lagged and clicks hung while the 3D world kept drawing) */
    sideTell(on ? { type: 'link', show: true, id: tab.id, url: tab.url, x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) } : { type: 'link', show: false }); }
  /* the dropdown under a chat's yellow Artifacts button: only this chat's artifacts, newest first, drawn exactly like the Model and mode menu beside it (her notes, 19 Nov 2026).
     Links are not kept anywhere any more: they are too passing, and a link can always be clicked again in the chat itself. */
  function filesHTML(c) { const arts = chatArts(c); return '<h6>Artifacts</h6>' + (arts.length ? arts.map(a => `<button type="button" data-open="${esc(JSON.stringify({ kind: 'file', title: a.title, path: a.path }))}"><i></i><span><b>${esc(a.title)}</b><small>${esc([a.note, a.at ? artWhen(a.at) : ''].filter(Boolean).join(' · '))}</small></span></button>`).join('') : '<p>No artifacts yet. A page this chat makes for you is kept here.</p>'); }
  function sideDraw() { const o = sideOf(SIDE.th), c = chatOf(SIDE.th); if (o.cur !== 'proto' && !o.tabs.some(x => x.id === o.cur)) o.cur = wb !== null ? 'proto' : ''; if (wb === null && (o.cur === 'proto' || !o.cur)) o.cur = (o.tabs[o.tabs.length - 1] || {}).id || ''; if (!o.tabs.length || !o.cur) return closeSide();      /* nothing open: no panel, and no bar over the prototype (19 Nov 2026: the Files tab is gone; the list is the dropdown under the chat's yellow button, and each thing picked there is a tab here) */
    const tab = o.tabs.find(x => x.id === o.cur), peek = o.cur === 'proto', DOC = '<svg class="tdoc" width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 2h5l3 3v9H4z"/><path d="M9 2v3h3"/></svg>', tb = (id, label, x, art) => `<button type="button" role="tab" data-t="${id}" aria-selected="${o.cur === id}">${art ? DOC : ''}<span>${esc(label)}</span>${x ? `<i data-x="${id}" aria-label="Close this tab">×</i>` : ''}</button>`;
    $('stabs').innerHTML = (wb !== null ? tb('proto', 'Prototype') : '') + o.tabs.map(x => tb(x.id, x.title, 1, x.kind === 'file')).join('');      /* an artifact's tab wears a small page icon, so it reads as an artifact and not a website (her note, 19 Nov 2026) */
    sideEl.classList.toggle('peek', peek); sideEl.dataset.show = tab ? tab.kind : o.cur; $('sideout').style.display = tab && tab.kind === 'link' ? '' : 'none';
    if (peek) sideEl.style.bottom = 'auto'; const tabs = peek ? sideEl.offsetHeight + 'px' : '0px';      /* exactly the bar's own height, so the prototype starts where the bar ends */ if (document.documentElement.style.getPropertyValue('--tabs') !== tabs) { document.documentElement.style.setProperty('--tabs', tabs); if (typeof fitBp === 'function') fitBp(); }      /* the prototype makes room for the row of tabs above it */
    const src = tab && (tab.kind === 'file' ? '/f' + encodeURI(tab.path) : !NATIVE ? tab.url : '') || 'about:blank'; if (sideIf.dataset.src !== src) { sideIf.dataset.src = src; sideIf.src = src; }
    placeSide(); sideSave(); }
  function sideShow() { SIDE.th = thread; sideEl.classList.add('on'); B.classList.add('siding'); sideDraw(); clearInterval(SIDE.t); SIDE.t = setInterval(sideTick, 400); }      /* the chat can still be sliding or resizing, so the panel keeps itself lined up with it while it is showing */
  function sideTick() { if (SIDE.th !== thread || !B.classList.contains('chat-on') || B.classList.contains('full') || (wb === null && sideOf(SIDE.th).cur === 'proto')) return closeSide(); placeSide(); }      /* it belongs to one chat: it goes when that chat does */
  function closeSide() { if (!sideEl.classList.contains('on')) return; clearInterval(SIDE.t); sideEl.classList.remove('on', 'peek'); B.classList.remove('siding', 'peekjoin'); document.documentElement.style.setProperty('--tabs', '0px'); if (typeof fitBp === 'function') fitBp(); sideNative(); }
  /* Esc out in the world (her ask, 19 Nov 2026): the page and its chat leave together the way a prototype and its chat do: the page sinks and fades while the chat slides down on the same curve (page.css, "leaving") */
  /* out in the world the panel moves the way a prototype does (her ask, 8 Dec 2026): it grows out of its chat's plant on the prototype's curve and, on the way
     out, shrinks back into the plant and fades at the very end, with the same timings as enter / leave in part 12. A chat with no plant on screen (Ask Claude)
     keeps the plain sink and rise. */
  const plantAt = th => { const r = UI.plantRect && UI.plantRect(th); return r && r.width > 2 && r.height > 2 && r.left + r.width > 0 && r.top + r.height > 0 && r.left < innerWidth && r.top < innerHeight ? r : null; };
  function leaveSide(closed) { if (sideEl.dataset.out) return; const now = sideEl.getBoundingClientRect(), to = wb === null ? plantAt(SIDE.th) : null;
    sideEl.dataset.out = '1'; clearInterval(SIDE.t); sideNative(); chat.style.transition = 'transform .56s cubic-bezier(.6,0,.75,-.2)';
    const keys = to ? [{ transform: 'none', borderRadius: '26px', opacity: 1, transformOrigin: '0 0' }, { opacity: 1, offset: .9 }, { transform: flip(to, now), borderRadius: '60px', opacity: 0, transformOrigin: '0 0' }]
      : [{ transform: 'none', opacity: 1 }, { opacity: 1, offset: .55 }, { transform: 'translateY(46px) scale(.94)', opacity: 0 }];
    const a = sideEl.animate(keys, { duration: 560, easing: to ? 'cubic-bezier(.75,0,.8,.15)' : 'cubic-bezier(.6,0,.75,-.2)', fill: 'forwards' }), end = () => { if (!sideEl.dataset.out) return; a.cancel(); delete sideEl.dataset.out; closeSide(); chat.style.transition = ''; };
    a.onfinish = end; setTimeout(end, 580);      /* a clock as well, like the prototype's leave: an animation can stall (a hidden window), and the panel must never stay half gone */
    if (!closed) UI.chat(false); }
  /* reopening a chat brings back the tabs it had open (her ask, 30 Nov 2026: Esc then opening the chat again showed only the chat). The tabs were always kept per chat
     in SIDE.by while the page is loaded; now the panel comes back with them, the one she was on in front, rising in as it sank out. The Mac app's browser view
     (a link's page) waits until the rise is done, since it cannot fade. */
  function sideBack() { const o = SIDE.by[thread]; if (!o || !o.tabs.length || !B.classList.contains('chat-on') || B.classList.contains('full') || (sideEl.classList.contains('on') && SIDE.th === thread)) return;
    if (sideEl.dataset.out) return setTimeout(sideBack, 120);      /* still sinking out from the Esc a moment ago: come back once it is gone */
    SIDE.rise = 1; sideShow(); if (!sideEl.classList.contains('on')) { SIDE.rise = 0; return; }
    const to = sideEl.getBoundingClientRect(), from = wb === null ? plantAt(thread) : null;
    const done = () => { if (!SIDE.rise) return; SIDE.rise = 0; SIDE.sent = ''; sideNative(); }; setTimeout(done, 600);
    (from ? sideEl.animate([{ transform: flip(from, to), borderRadius: '60px', transformOrigin: '0 0' }, { transform: 'none', borderRadius: '26px', transformOrigin: '0 0' }], { duration: 560, easing: 'cubic-bezier(.2,.85,.25,1)' })
      : sideEl.animate([{ transform: 'translateY(46px) scale(.94)', opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 480, easing: 'cubic-bezier(.2,.8,.3,1)' })).onfinish = done; }
  /* the chat closing any way at all (Esc, its ×, a click on its plant, the tour) takes the panel with it on the same curve; before, only Esc did, and every other way
     the panel just vanished a moment later. Opening the chat again brings it back. */
  UI.onChat.push(() => { if (chat.classList.contains('on')) return setTimeout(sideBack, 0);
    if (sideEl.classList.contains('on') && !sideEl.classList.contains('peek') && SIDE.th === thread && wb === null && !B.classList.contains('full') && !B.classList.contains('leaving')) leaveSide(true); });
  function sideTab(it) { const o = sideOf(thread); let tab = o.tabs.find(x => it.kind === 'file' ? x.path === it.path : x.url === it.url); if (!tab) { tab = Object.assign({ id: 's' + (++SIDE.n) }, it); o.tabs.push(tab); } o.cur = tab.id; sideShow(); return tab; }
  function openSide(v) { sideTab({ kind: 'file', title: v.title || 'A page', path: v.path }); }
  /* the dropdown under the yellow button in a chat's header */
  const cfm = $('cfmenu');
  function filesMenu(on) { const c = chatOf(thread); if (on === undefined) on = !cfm.classList.contains('on'); if (on && c) { cfm.innerHTML = filesHTML(c); $('cmenu').classList.remove('on'); $('cmmenu').classList.remove('on'); } cfm.classList.toggle('on', !!(on && c)); sideNative(); }
  function sideFiles() { delete sideOf(thread).ftab; filesMenu(true); }
  /* a link she clicks opens beside the chat as a tab. It is not kept anywhere once the tab is closed (19 Nov 2026) */
  function openLink(url, title) { if (!SIDE_WEB) return window.open(url, '_blank', 'noopener'); const t = title && !/^https?:/.test(title) ? title.trim().slice(0, 80) : hostOf(url), c = chatOf(thread);
    sideTab({ kind: 'link', title: t, url }); }
  msgs.addEventListener('click', e => { const a = e.target.closest('a[href]'); if (!a || !/^https?:/.test(a.href) || !SIDE_WEB || e.metaKey) return; e.preventDefault(); openLink(a.href, a.textContent); });      /* Command-click still sends it to her browser */
  /* the Mac app says what the page turned out to be called, so the tab and the shelf carry its real name */
  window.meadowLink = d => { for (const th in SIDE.by) { const tab = SIDE.by[th].tabs.find(x => x.id === d.id); if (!tab) continue; if (d.at) tab.at = d.at; if (d.title && d.title !== tab.title) { tab.title = d.title.slice(0, 80); sideSave();
        if (th === SIDE.th && sideEl.classList.contains('on')) sideDraw(); } } };
  $('stabs').onclick = e => { const x = e.target.closest('[data-x]'), b = e.target.closest('[data-t]'), o = sideOf(SIDE.th); if (!b) return;
    if (x) { const i = o.tabs.findIndex(t => t.id === x.dataset.x); if (i < 0) return; const gone = o.tabs.splice(i, 1)[0]; if (gone.kind === 'link' && NATIVE) window.webkit.messageHandlers.meadow.postMessage({ type: 'linkclose', id: gone.id }); if (o.cur === gone.id) o.cur = (o.tabs[i] || o.tabs[i - 1] || { id: wb !== null ? 'proto' : '' }).id; return sideDraw(); }
    o.cur = b.dataset.t; sideDraw(); };
  /* moving tabs (her ask, 7 Dec 2026): press a tab and slide it sideways; the tabs it passes step aside, and it settles where it is let go. A press that does not
     move is still a plain click. Prototype stays first and is not moved. The order lives in the chat's tab list, so it is kept when the chat closes and reopens. */
  const TD = { b: null };
  $('stabs').addEventListener('pointerdown', e => { const b = e.target.closest('[data-t]'); if (!b || e.button !== 0 || e.target.closest('[data-x]') || b.dataset.t === 'proto') return;
    const all = [...$('stabs').querySelectorAll('[data-t]')].filter(x => x.dataset.t !== 'proto'); if (all.length < 2) return;
    Object.assign(TD, { b, all, id: e.pointerId, x0: e.clientX, on: false, i: all.indexOf(b), to: all.indexOf(b), R: all.map(x => x.getBoundingClientRect()) }); });
  addEventListener('pointermove', e => { if (!TD.b || e.pointerId !== TD.id) return; let dx = e.clientX - TD.x0;
    if (!TD.on) { if (Math.abs(dx) < 5) return; TD.on = true; try { TD.b.setPointerCapture(e.pointerId); } catch (er) {} TD.b.classList.add('drag'); $('stabs').classList.add('moving'); }
    const R = TD.R, i = TD.i, me = R[i], gap = R.length > 1 ? R[1].left - R[0].right : 4, step = me.width + gap;
    dx = Math.max(R[0].left - me.left, Math.min(R[R.length - 1].right - me.right, dx));      /* it stays within the row */
    const L = me.left + dx, Rt = me.right + dx; let to = i; R.forEach((r, k) => { const c = r.left + r.width / 2; if (k > i && Rt > c) to = k; if (k < i && L < c && to >= i) to = k; });      /* it passes a tab once its leading edge crosses that tab's middle, so a wide tab can pass a narrow one */
    TD.to = to; TD.b.style.transform = `translateX(${dx}px)`;
    TD.all.forEach((x, k) => { if (k !== i) x.style.transform = k > i && k <= to ? `translateX(${-step}px)` : k < i && k >= to ? `translateX(${step}px)` : ''; }); });
  function tabDrop(e) { if (!TD.b || (e && e.pointerId !== TD.id)) return; const { b, all, i, to, R, on } = TD; TD.b = null; if (!on) return;
    TD.ate = Date.now();      /* the click that ends a move does not also switch tabs */
    const end = to > i ? R[to].right - R[i].right : to < i ? R[to].left - R[i].left : 0;
    b.classList.add('settle'); b.style.transform = `translateX(${end}px)`;
    setTimeout(() => { const o = sideOf(SIDE.th), ids = all.map(x => x.dataset.t), [m] = ids.splice(i, 1); ids.splice(to, 0, m);
      o.tabs.sort((p, q) => ids.indexOf(p.id) - ids.indexOf(q.id)); $('stabs').classList.remove('moving'); sideDraw(); }, 170); }
  addEventListener('pointerup', tabDrop); addEventListener('pointercancel', tabDrop);
  $('stabs').addEventListener('click', e => { if (TD.ate && Date.now() - TD.ate < 400) { e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  cfm.onclick = e => { e.stopPropagation(); const op = e.target.closest('[data-open]'); if (!op) return; const it = JSON.parse(op.dataset.open); filesMenu(false); sideTab({ kind: 'file', title: it.title, path: it.path }); };      /* each one she picks opens as its own tab (next to Prototype, when beside one); every tab has its own × */
  addEventListener('pointerdown', e => { if (cfm.classList.contains('on') && !cfm.contains(e.target) && e.target.id !== 'cfiles') filesMenu(false); });
  addEventListener('keydown', e => { if (e.key === 'Escape' && cfm.classList.contains('on')) { filesMenu(false); e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  $('sideout').onclick = () => { const o = sideOf(SIDE.th), tab = o.tabs.find(x => x.id === o.cur); if (tab && tab.url) window.open(tab.at || tab.url, '_blank', 'noopener'); };
  $('sidex').onclick = () => { const o = sideOf(SIDE.th); if (NATIVE) o.tabs.forEach(t => t.kind === 'link' && window.webkit.messageHandlers.meadow.postMessage({ type: 'linkclose', id: t.id })); o.tabs = []; o.cur = 'proto'; closeSide(); sideSave(); };      /* the panel's × closes its tabs for good, so reopening the chat does not bring them back (Esc only puts them away) */ addEventListener('resize', placeSide); new ResizeObserver(placeSide).observe(chat);
  addEventListener('pointerup', () => setTimeout(sideNative, 40), true);      /* a menu just opened or closed: the browser view steps aside or comes back at once */
  addEventListener('keydown', e => { if (e.key === 'Escape' && sideEl.classList.contains('on') && !sideEl.classList.contains('peek')) { if (wb !== null) { sideOf(SIDE.th).cur = 'proto'; sideDraw(); } else leaveSide(); e.stopImmediatePropagation(); e.preventDefault(); } }, true);      /* Esc: back to the prototype, or out in the world the panel closes */
