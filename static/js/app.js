// Full Flask navigations keep the menu and content positions independently.
// Never store POST bodies or account recovery URLs.
(() => {
  const sidebar = document.querySelector('.sidebar');
  const drawer = sidebar?.querySelector('.sidebar-body');
  const toggle = sidebar?.querySelector('[data-menu]');
  const mobile = matchMedia('(max-width: 900px)');
  const page = location.pathname;
  const key = 'waypoint.scroll.v1';
  const read = () => {
    try { return JSON.parse(sessionStorage.getItem(key)) || {}; }
    catch { return {}; }
  };
  const write = state => {
    try { sessionStorage.setItem(key, JSON.stringify(state)); } catch {}
  };
  const state = read();
  const pending = state.pending;
  delete state.pending;
  if (page.startsWith('/auth/')) {
    delete state.pages;
    delete state.menu;
  }
  write(state);

  function setOpen(open) {
    if (!sidebar) return;
    if (!open && sidebar.classList.contains('is-open')) {
      write({...read(), menu:drawer.scrollTop});
    }
    sidebar.classList.toggle('is-open',open);
    toggle.setAttribute('aria-expanded',String(open));
    if (open) drawer.scrollTop = read().menu || 0;
  }
  toggle?.addEventListener('click',()=>setOpen(!sidebar.classList.contains('is-open')));
  document.addEventListener('keydown',event=>{
    if (event.key==='Escape' && sidebar?.classList.contains('is-open')) {
      setOpen(false);
      toggle.focus({preventScroll:true});
    }
  });
  document.addEventListener('click',event=>{
    if (sidebar && !sidebar.contains(event.target)) setOpen(false);
    const dismiss=event.target.closest('[data-dismiss]');
    if (dismiss) dismiss.closest('.toast').remove();

  });

  // Carry a short trail of GET pages per tab. Return links never replay a POST.
  const local = path => typeof path==='string' && path.startsWith('/') &&
    !path.startsWith('//') && !path.includes('\\') && !path.startsWith('/auth/');
  const here=location.pathname+location.search;
  const incoming=pending && Date.now()-pending.time<30000 && pending.target===page;
  const previous=history.state?.waypointTrail ?? (incoming ? pending.trail : []);
  const trail=(Array.isArray(previous)?previous:[]).filter(x=>local(x?.url) && x.url!==here).slice(-10);
  history.replaceState({...history.state,waypointTrail:trail},'');
  const back=document.querySelector('.return-link,.standby-back');
  if (back && trail.length) {
    const last=trail[trail.length-1];
    back.href=last.url;
    const parent=back.closest('.return-nav');
    if (parent) parent.hidden=false;
    const labels={'public.home':'flights','public.status':'flight status','public.weekend':'weekend roulette',
      'public.alternatives':'alternatives','customer.waitlist':'waitlist','staff.flights':'schedule',
      'staff.passengers':'passengers','customer.home':'overview','agent.home':'overview','staff.home':'overview',
      'customer.flights':'my flights','agent.flights':'my flights','customer.purchase':'reservation','agent.purchase':'reservation'};
    const label=labels[last.screen] ? 'Back to '+labels[last.screen] : 'Back';
    if (back.matches('.standby-back')) back.lastChild.textContent=' '+label;
    else back.querySelector('[data-return-label]').textContent=label;
  }

  function remember(target,menuLink=false,keepPosition=false,anchor=null,returning=false) {
    const next=read();
    if (sidebar) next.menu=mobile.matches ? (sidebar.classList.contains('is-open') ? drawer.scrollTop : next.menu) : sidebar.scrollTop;
    next.pages={...next.pages,[page]:window.scrollY};
    const nextTrail=returning ? trail.slice(0,-1) : (target===page && page!=='/') || !local(here) || document.body.dataset.screen==='staff.status' ? trail :
      [...trail,{url:here,screen:document.body.dataset.screen,y:window.scrollY}];
    next.pending={trail:target.startsWith('/auth/')?[]:nextTrail,
      returnY:returning ? trail.at(-1)?.y : undefined,target,from:page,y:window.scrollY,menuLink,keepPosition,anchor,time:Date.now(),
      tables:Array.from(document.querySelectorAll('.table-scroll'),t=>t.scrollLeft)};
    write(next);
  }
  document.addEventListener('click',event=>{
    const a=event.target.closest('a[href]');
    if (!a || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey ||
        event.shiftKey || event.altKey || a.target || a.origin!==location.origin || a.hash) return;
    remember(a.pathname,!!a.closest('.sidebar nav'),!!a.closest('.search-tabs,.auth-segments,.role-picker,.page-tabs'),null,a===back);
  });
  document.addEventListener('submit',event=>{
    if (event.defaultPrevented) return;
    const form=event.target;
    const number=form.querySelector('input[name=number][type=hidden]');
    const anchor=form.matches('.inline-form') && number
      ? {number:number.value,top:form.getBoundingClientRect().top} : null;
    remember(new URL(form.action).pathname,false,false,anchor);
  });

  function restoreMenu() {
    if (sidebar && !mobile.matches) sidebar.scrollTop=read().menu || 0;
  }
  restoreMenu();
  mobile.addEventListener('change',()=>{setOpen(false);restoreMenu();});
  window.addEventListener('pageshow',event=>{
    if (event.persisted) { setOpen(false); restoreMenu(); }
  });
  if (location.hash || performance.getEntriesByType('navigation')[0]?.type!=='navigate') return;
  const fresh=pending && Date.now()-pending.time<30000;
  const same=fresh && pending.from===page;
  const linked=fresh && pending.target===page;
  const y=linked && Number.isFinite(pending.returnY) ? pending.returnY : same || (linked && pending.keepPosition) ? pending.y :
    linked && pending.menuLink ? state.pages?.[page] : undefined;
  const anchor=same && pending.anchor;
  const row=anchor && Array.from(document.querySelectorAll('.inline-form input[name=number]'))
    .find(input=>input.value===anchor.number)?.form;
  const error=document.querySelector('.field-error,.inline-alert.error');
  if (same) document.querySelectorAll('.table-scroll').forEach((t,i)=>{t.scrollLeft=pending.tables[i] || 0;});
  function restore() {
    restoreMenu();
    if (Number.isFinite(y)) window.scrollTo(0,y);
    if (row) window.scrollBy(0,row.getBoundingClientRect().top-anchor.top);
    if (error) {
      const box=error.getBoundingClientRect();
      if (box.top<(mobile.matches?80:12) || box.bottom>innerHeight)
        (error.closest('.field') || error).scrollIntoView({block:'center'});
    }
  }
  restore();
  // Compensate for late font metrics only before the user starts interacting.
  let touched=false;
  for (const name of ['wheel','touchstart','pointerdown','keydown'])
    window.addEventListener(name,()=>{touched=true;},{once:true,passive:true});
  document.fonts.ready.then(()=>{if (!touched) restore();});
})();

{
  const warning = document.getElementById('schedule-warning');
  if (warning && warning.showModal) {
    warning.close();
    warning.showModal();
    document.getElementById('dismiss-overlap').onclick = () => warning.close();
  }
}

// Show the scrolling cue only when columns actually extend beyond the panel.
for (const region of document.querySelectorAll('.table-scroll')) {
  const table=region.querySelector('table');
  if (!table) continue;
  const hint=document.createElement('p');
  hint.className='table-hint';
  hint.textContent='Scroll sideways for more columns ↔';
  region.before(hint);
  function updateWidth() {
    const wide=region.scrollWidth>region.clientWidth+1;
    hint.hidden=!wide;
    if (wide) {
      region.tabIndex=0;
      region.setAttribute('role','region');
      region.setAttribute('aria-label',region.closest('.panel')?.querySelector('h2')?.textContent || 'Scrollable table');
    } else {
      for (const attr of ['tabindex','role','aria-label']) region.removeAttribute(attr);
    }
  }
  updateWidth();
  if (typeof ResizeObserver!=='undefined') {
    const observer=new ResizeObserver(updateWidth);
    observer.observe(region);
    observer.observe(table);
  }
}
