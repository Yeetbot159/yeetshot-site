// The wiki's extras. The pages work without this file.
(() => {
  const $ = (s, r = document) => [...r.querySelectorAll(s)], calm = matchMedia("(prefers-reduced-motion:reduce)").matches, K = "yeetshot-read";
  const ask = $(".ask")[0];
  if (ask && window.HTMLDialogElement) { ask.hidden = false; ask.onclick = () => $(".finder")[0].click(); }

  // the reading log: a page counts as read once its end was on the screen
  let read = [];
  try { read = JSON.parse(localStorage.getItem(K)) || []; } catch (e) {}
  const links = $(".side li a"), name = a => new URL(a.href).pathname.split("/").filter(Boolean).pop(), all = links.map(name), here = $(".side a[aria-current]")[0];
  const draw = () => {
    links.forEach((a, i) => a.classList.toggle("read", read.includes(all[i])));
    $("[data-page]").forEach(c => c.classList.toggle("read", read.includes(c.dataset.page)));
    const log = $(".log")[0], n = all.filter(x => read.includes(x)).length;
    if (!log) return;
    log.hidden = !n;
    $("b", log)[0].textContent = n === all.length ? `All ${n} pages read. You know this port better than most.` : `${n} of ${all.length} pages read.`;
    requestAnimationFrame(() => $("i", log)[0].style.width = n / all.length * 100 + "%");
  };
  const keep = () => { try { localStorage.setItem(K, JSON.stringify(read)); } catch (e) {} draw(); };
  draw();
  $(".log button").forEach(b => b.onclick = () => { read = []; keep(); });
  if (here && !read.includes(name(here))) {
    const o = new IntersectionObserver(l => { if (!l[0].isIntersecting) return; o.disconnect(); read.push(name(here)); keep(); });
    setTimeout(() => o.observe($(".turn")[0]), 3000);
  }

  // "On this page" follows you
  const toc = $(".onpage a"), heads = toc.map(a => document.getElementById(decodeURIComponent(a.hash.slice(1))));
  if (toc.length) {
    const mark = document.createElement("i"), nav = $(".onpage")[0];
    mark.className = "mark"; $(".onpage ul")[0].append(mark);
    let wait = 0;
    const spy = () => {
      wait = 0;
      let k = heads.findLastIndex(h => h.getBoundingClientRect().top < 140);
      if (scrollY + innerHeight > document.documentElement.scrollHeight - 80) k = toc.length - 1;
      k = Math.max(k, 0);
      toc.forEach((a, i) => i === k ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"));
      mark.style.transform = `translateY(${toc[k].offsetTop}px)`; mark.style.height = toc[k].offsetHeight + "px";
      if (nav.scrollHeight > nav.clientHeight) nav.scrollTop = toc[k].offsetTop - nav.clientHeight / 2;
    };
    addEventListener("scroll", () => wait ||= requestAnimationFrame(spy), {passive: true}); addEventListener("resize", spy); spy();
  }

  // copy a command, or the address of a heading
  if (navigator.clipboard) {
    const copy = (b, text, done) => b.onclick = e => { e.preventDefault(); navigator.clipboard.writeText(text).then(() => { const t = b.textContent; b.textContent = done; setTimeout(() => b.textContent = t, 1500); }); };
    $("main pre").forEach(p => {
      const box = document.createElement("div"), b = document.createElement("button");
      box.className = "code"; p.replaceWith(box); b.type = "button"; b.className = "mini"; b.textContent = "Copy"; box.append(p, b); copy(b, p.textContent.trimEnd(), "Copied");
    });
    $("main :is(h2,h3)[id]").forEach(h => {
      const a = document.createElement("a");
      a.className = "here"; a.href = "#" + h.id; a.textContent = "#"; a.setAttribute("aria-label", "Copy the link to: " + h.textContent); h.append(" ", a); copy(a, a.href, "Link copied");
    });
  }

  // hard words explain themselves: the first time each one is on a page
  const base = document.currentScript.src.replace(/assets\/docs\.js.*/, "");
  if (here && name(here) !== "glossary") fetch(base + "assets/words.json").then(r => r.json()).then(words => {
    const tip = document.createElement("div");
    tip.className = "tip"; tip.id = "tip"; tip.setAttribute("role", "tooltip"); tip.hidden = true; document.body.append(tip);
    const walk = document.createTreeWalker($("main")[0], NodeFilter.SHOW_TEXT, n => n.parentElement.closest("a,code,pre,h1,h2,h3,button,.lead,.end,.trail,.stop,script") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT);
    const texts = [];
    while (walk.nextNode()) texts.push(walk.currentNode);
    words.filter(w => !/^(Build|Stable|Nightly|Longshot)/.test(w[0])).sort((a, b) => b[0].length - a[0].length).forEach(([w, says, id]) => {
      const re = new RegExp("(?<![\\w-])" + w + "s?(?![\\w-])", /^[A-Z]{2}/.test(w) ? "" : "i"), k = texts.findIndex(t => re.test(t.data));
      if (k < 0) return;
      const t = texts[k], m = t.data.match(re), mid = t.splitText(m.index), rest = mid.splitText(m[0].length), a = document.createElement("a");
      a.className = "word"; a.href = base + "glossary/#" + id; mid.replaceWith(a); a.append(mid); texts.splice(k + 1, 0, rest);
      const show = () => {
        tip.innerHTML = "<b></b><span></span>"; tip.firstChild.textContent = w; tip.lastChild.textContent = says; tip.hidden = false; a.setAttribute("aria-describedby", "tip");
        const r = a.getClientRects()[0], up = r.top > tip.offsetHeight + 12;
        tip.style.left = Math.max(16, Math.min(r.left, document.documentElement.clientWidth - tip.offsetWidth - 16)) + scrollX + "px";
        tip.style.top = (up ? r.top - tip.offsetHeight - 8 : r.bottom + 8) + scrollY + "px";
      }, hide = () => { tip.hidden = true; a.removeAttribute("aria-describedby"); };
      a.onmouseenter = a.onfocus = show; a.onmouseleave = a.onblur = hide;
    });
    addEventListener("keydown", e => { if (e.key === "Escape") tip.hidden = true; });
  }).catch(() => {});

  // left and right arrows turn the page
  addEventListener("keydown", e => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || e.target.closest("input,dialog,pre")) return;
    const a = e.key === "ArrowRight" ? $(".turn .next")[0] : e.key === "ArrowLeft" ? $(".turn .prev")[0] : null;
    if (a) location.href = a.href;
  });
})();
