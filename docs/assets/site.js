// Small extras. Every page works without this file, and movement stays off for people who asked for less of it.
(() => {
  const base = document.currentScript.src.replace(/assets\/site\.js.*/, ""), $ = (s, r = document) => [...r.querySelectorAll(s)];
  const calm = matchMedia("(prefers-reduced-motion:reduce)").matches, mouse = matchMedia("(hover:hover)").matches;
  const HEART = "M12 20.5C5 15.5 2.5 12 2.5 8.5a4.8 4.8 0 0 1 9.5-1.5 4.8 4.8 0 0 1 9.5 1.5c0 3.5-2.5 7-9.5 12z", STAR = "M12 2l2.5 7.5L22 12l-7.5 2.500L12 22l-2.500-7.500L2 12l7.500-2.500z";
  const seen = (els, fn, at = .4) => { const o = new IntersectionObserver(l => l.forEach(e => { if (e.isIntersecting) { o.unobserve(e.target); fn(e.target); } }), {threshold: at}); els.forEach(e => o.observe(e)); };

  function toast(html) {
    $(".toast").forEach(t => t.remove());
    const t = document.createElement("div");
    t.className = "toast"; t.setAttribute("role", "status"); document.body.append(t);
    t.innerHTML = `<img src="${base}assets/logo-small.png" alt="" width="32" height="32"><span>${html}</span>`;
    setTimeout(() => t.remove(), 8000);
  }
  function burst(x, y, path, n, big) {
    const box = document.createElement("div");
    box.className = "hearts"; box.setAttribute("aria-hidden", "true"); box.style.left = x + "px"; box.style.top = y + "px";
    box.innerHTML = `<svg viewBox="0 0 24 24"><path d="${path}"/></svg>`.repeat(n);
    document.body.append(box);
    [...box.children].forEach((h, i) => {
      const t = i / (n - 1) * 6.28, d = (big ? 70 : 35) + i * 37 % (big ? 60 : 30);
      const end = big && !i ? "scale(4.5)" : `translate(${Math.cos(t) * d}px,${Math.sin(t) * d}px) rotate(${i * 47 % 80 - 40}deg) scale(${(big ? .6 : .3) + i % 3 * .2})`;
      h.animate([{transform: "scale(0)", opacity: 1}, {opacity: 1, offset: .6}, {transform: end, opacity: 0}], {duration: 800, easing: "cubic-bezier(.2,.8,.3,1)", fill: "both"});
    });
    setTimeout(() => box.remove(), 900);
  }
  const spot = (e, a) => { const b = a.getBoundingClientRect(); return [e.clientX || b.left + b.width / 2, e.clientY || b.top + b.height / 2]; };

  // checksums: a button that copies
  if (navigator.clipboard) $(".hash").forEach(h => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "mini"; b.textContent = "Copy"; h.after(" ", b);
    b.onclick = e => navigator.clipboard.writeText(h.textContent.trim()).then(() => { b.textContent = "Copied"; if (!calm) burst(...spot(e, b), STAR, 8); setTimeout(() => b.textContent = "Copy", 1600); });
  });

  document.addEventListener("click", e => {
    const a = e.target.closest("a");
    if (!a || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    if (/\.(msix|cer)$/.test(a.href)) {
      toast(location.pathname.includes("/install/") ? "The file comes from GitHub. Go on with the next line of this step." : `The file comes from GitHub. Next: <a href="${base}install/">the install guide</a>`);
      if (!calm) burst(...spot(e, a), STAR, 12, true);
    } else if (a.href.startsWith("https://ko-fi.com/") && !calm) {  // hearts first, then Ko-fi
      e.preventDefault();
      if ($(".hearts").length) return;
      burst(...spot(e, a), HEART, 13, true);
      setTimeout(() => location.href = a.href, 650);
    }
  });

  // light and dark: the header button and the front page's sun or moon both switch it
  const root = document.documentElement, theme = $(".theme")[0], hero = $(".hero")[0], shot = $(".shot")[0], light = matchMedia("(prefers-color-scheme:light)");
  const orb = document.createElement("button");
  orb.type = "button"; orb.className = "orb"; if (hero) hero.append(orb);
  const paint = t => {
    root.dataset.theme = t; theme.setAttribute("aria-pressed", t === "light");
    orb.title = t === "light" ? "Make it night" : "Make it day"; orb.setAttribute("aria-label", orb.title);
    $('meta[name="theme-color"]')[0].content = t === "light" ? "#f6efdf" : "#0b140f";
    const h = new Date().getHours();  // dark mode has an evening, a night and an early morning
    if (hero) hero.dataset.sky = t === "light" ? "day" : h >= 4 && h < 8 ? "dawn" : h >= 17 && h < 21 ? "dusk" : "night";
  };
  const flip = e => {
    const t = root.dataset.theme === "light" ? "dark" : "light", [x, y] = spot(e, e.currentTarget);
    try { localStorage.setItem("yeetshot-theme", t); } catch (err) {}
    if (calm || !document.startViewTransition) return paint(t);
    root.classList.add("flip");
    const v = document.startViewTransition(() => paint(t));
    v.ready.then(() => root.animate({clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y))}px at ${x}px ${y}px)`]}, {duration: 650, easing: "ease-in-out", pseudoElement: "::view-transition-new(root)"})).catch(() => {});
    v.finished.finally(() => root.classList.remove("flip"));
  };
  paint(root.dataset.theme); theme.onclick = orb.onclick = flip;
  light.addEventListener("change", e => { let own; try { own = localStorage.getItem("yeetshot-theme"); } catch (err) {} if (!own) paint(e.matches ? "light" : "dark"); });

  // stats page: today's commits, asked from GitHub when the page opens
  const work = $("#work")[0];
  if (work) {
    const from = new Date(); from.setHours(0, 0, 0, 0);
    const get = u => fetch("https://api.github.com/repos/Yeetbot159/Yeetshot/commits?per_page=" + u).then(r => r.ok ? r.json() : Promise.reject());
    get("100&since=" + from.toISOString()).then(async l => {
      const b = $("#today")[0], p = $("#newest")[0], c = l[0] || (await get("1"))[0];
      b.textContent = l.length > 99 ? "100+" : l.length; b.parentElement.hidden = false;
      if (!c) return;
      const m = Math.max(0, Math.round((Date.now() - new Date(c.commit.committer.date)) / 60000)), a = document.createElement("a");
      a.href = c.html_url; a.textContent = c.commit.message.split("\n")[0];
      const ago = (n, w) => `${n} ${w}${n === 1 ? "" : "s"} ago`;
      p.append("Newest: ", a, " (" + (m < 60 ? ago(m, "minute") : m < 2880 ? ago(Math.round(m / 60), "hour") : ago(Math.round(m / 1440), "day")) + ")"); p.hidden = false;
    }).catch(() => {});  // GitHub not reachable: the rest of the page still stands
  }

  // quick search: press / or Ctrl+K, or the button at the bottom
  if (window.HTMLDialogElement) {
    const d = document.createElement("dialog");
    d.className = "find"; d.setAttribute("aria-label", "Search this site");
    d.innerHTML = '<input type="search" placeholder="Search this site" aria-label="Search this site" autocomplete="off"><ul></ul><p class="small">Up and down to choose, Enter to open, Esc to close.</p>';
    document.body.append(d);
    const box = d.querySelector("input"), ul = d.querySelector("ul");
    let all;
    const draw = () => {
      const w = box.value.toLowerCase().split(/\s+/).filter(Boolean);
      const hits = (all || []).filter(([t, , p]) => w.every(x => (t + " " + p).toLowerCase().includes(x)) && (w.length || !p)).slice(0, 8);
      ul.replaceChildren(...hits.map(([t, u, p]) => {
        const li = document.createElement("li"), a = document.createElement("a"), i = document.createElement("small");
        a.href = base + u + (p ? "#:~:text=" + encodeURIComponent(t).replace(/-/g, "%2D") : ""); a.textContent = t; i.textContent = p; a.append(i); li.append(a);
        a.onclick = () => d.close(); return li;
      }));
      if (all && !hits.length) ul.innerHTML = "<li>Nothing found. Try another word.</li>";
    };
    const show = () => { if (d.open) return; d.showModal(); box.select(); if (all) return draw(); fetch(base + "assets/search.json", {cache: "no-cache"}).then(r => r.json()).then(x => { all = x; draw(); }).catch(() => ul.innerHTML = "<li>Search could not load.</li>"); };
    $(".finder")[0].onclick = show; box.oninput = draw;
    d.onclick = e => { if (e.target === d) d.close(); };
    d.onkeydown = e => {
      const l = $("a", ul), k = l.indexOf(document.activeElement);
      if (e.key === "ArrowDown" && l.length) { l[(k + 1) % l.length].focus(); e.preventDefault(); }
      if (e.key === "ArrowUp" && l.length) { k < 1 ? box.focus() : l[k - 1].focus(); e.preventDefault(); }
      if (e.key === "Enter" && k < 0 && l[0]) { l[0].click(); e.preventDefault(); }
    };
    addEventListener("keydown", e => {
      if (e.key === "/" && !e.target.closest("input,textarea") || e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); show(); }
    });
  }
  // the trail: press a stop to read about it
  $(".trail button").forEach(b => b.onclick = () => {
    $(".trail button").forEach(x => x.setAttribute("aria-pressed", x === b));
    const box = b.closest(".trail").nextElementSibling;
    box.querySelector("h3").textContent = $("span", b)[0].textContent; box.querySelector("p").innerHTML = b.nextElementSibling.innerHTML;
    if (!calm) box.animate([{opacity: 0, transform: "translateY(.6rem)"}, {}], 250);
  });
  if (calm) return;

  // a secret: up up down down left right left right b a
  const code = "ArrowUp ArrowUp ArrowDown ArrowDown ArrowLeft ArrowRight ArrowLeft ArrowRight b a".split(" ");
  let at = 0;
  addEventListener("keydown", e => {
    at = e.key === code[at] ? at + 1 : e.key === code[0] ? 1 : 0;
    if (at < code.length) return;
    at = 0;
    for (let k = 0; k < 28; k++) {
      const i = new Image(64, 64), x = Math.random() * 100, s = .5 + Math.random();
      i.src = base + "assets/logo-small.png"; i.alt = ""; i.className = "flyer"; document.body.append(i);
      i.animate([{transform: `translate(${x}vw,-90px) rotate(135deg) scale(${s})`}, {transform: `translate(${x}vw,105vh) rotate(135deg) scale(${s})`}], {duration: 900 + Math.random() * 900, delay: k * 70, easing: "ease-in", fill: "backwards"}).onfinish = () => i.remove();
    }
    toast("You found the secret. It is raining hookshots.");
  });

  // the hookshot aims at the pointer, the forest moves a little, and a click fires
  const again = (el, c) => { el.classList.remove(c); void el.offsetWidth; el.classList.add(c); };
  if (hero) {
    if (mouse) {
      hero.addEventListener("pointermove", e => {
        const b = shot.getBoundingClientRect(), x = (e.clientX - b.left - b.width / 2) / innerWidth, y = (e.clientY - b.top - b.height / 2) / innerHeight;
        shot.style.rotate = Math.max(-9, Math.min(9, (x + y) * 14)) + "deg";
        hero.style.setProperty("--m", (.5 - e.clientX / innerWidth).toFixed(3));
      });
      hero.addEventListener("pointerleave", () => shot.style.rotate = "");
    }
    shot.addEventListener("click", e => { again(shot, "again"); burst(e.clientX, e.clientY, STAR, 10, true); });
    let here = false;
    new IntersectionObserver(l => here = l[0].isIntersecting).observe(hero);
    setInterval(() => {  // a shooting star now and then
      if (!here || document.hidden || /d(ay|awn)/.test(hero.dataset.sky)) return;
      const s = document.createElement("i");
      s.className = "star"; s.style.left = 20 + Math.random() * 70 + "%"; s.style.top = Math.random() * 25 + "%";
      hero.append(s); setTimeout(() => s.remove(), 1300);
    }, 5000);
  }
  $(".banner img").forEach(i => i.addEventListener("click", () => again(i, "again")));

  // the trail draws itself, and the hookshot flies along it to where the port is now
  $(".trail").forEach(t => { t.classList.add("wait"); seen([t], () => {
    t.classList.remove("wait");
    const way = $(".done", t)[0], svg = $("svg", t)[0];
    if (innerWidth <= 768) return;
    const i = new Image(40, 40), len = way.getTotalLength(), sx = svg.clientWidth / 1000, sy = svg.clientHeight / 260, pts = [...Array(41)].map((_, k) => way.getPointAtLength(len * k / 40));
    i.src = base + "assets/logo-small.png"; i.alt = ""; i.className = "rider"; t.append(i);
    i.animate(pts.map((p, k) => { const q = pts[Math.min(40, k + 1)], o = pts[Math.max(0, k - 1)]; return {transform: `translate(${p.x * sx - 20}px,${p.y * sy - 58}px) rotate(${Math.atan2((q.y - o.y) * sy, (q.x - o.x) * sx) * 57.3 + 45}deg)`}; }), {duration: 2200, delay: 300, easing: "ease-in-out", fill: "both"});
    addEventListener("resize", () => i.remove(), {once: true});
  }); });

  // numbers count up
  seen($(".tiles b:not(#today)"), b => {
    const end = +b.textContent.replace(/\D/g, ""), t0 = performance.now();
    (function f(t) { const p = Math.min(1, Math.max(0, t - t0) / 1100); b.textContent = Math.round(end * (1 - (1 - p) ** 3)).toLocaleString("en-US"); if (p < 1) requestAnimationFrame(f); })(t0);
  }, 1);

  // the version history lights up as you pass it
  const tl = $(".tl li"); tl.forEach(l => l.classList.add("dim")); seen(tl, l => l.classList.remove("dim"), .6);

  // cards lean towards the pointer, with a light under it
  if (mouse) $(".chan,.cards>*").forEach(c => {
    c.classList.add("lit");
    c.addEventListener("pointermove", e => {
      const b = c.getBoundingClientRect(), x = (e.clientX - b.left) / b.width, y = (e.clientY - b.top) / b.height;
      c.style.setProperty("--x", x * 100 + "%"); c.style.setProperty("--y", y * 100 + "%");
      c.style.transform = `perspective(900px) rotateX(${(.5 - y) * 5}deg) rotateY(${(x - .5) * 5}deg) translateY(-3px)`;
    });
    c.addEventListener("pointerleave", () => c.style.transform = "");
  });

  // install guide: sparks for each step, and a flight across the screen for the last one
  $("[data-step]").forEach((c, _, all) => c.addEventListener("change", () => {
    if (!c.checked) return;
    const b = c.getBoundingClientRect();
    burst(b.left + b.width / 2, b.top + b.height / 2, STAR, 12, true);
    if (!all.every(x => x.checked)) return;
    const i = new Image(120, 120);
    i.src = base + "assets/logo.webp"; i.alt = ""; i.className = "flyer"; document.body.append(i);
    i.animate([{transform: "translate(-130px,100vh)"}, {transform: "translate(100vw,-130px)"}], {duration: 1100, easing: "cubic-bezier(.4,0,.7,1)"}).onfinish = () => i.remove();
    toast(`All five steps done. <a href="${base}help/">Tell us how it went</a>`);
  }));
})();
