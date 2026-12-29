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
    b.type = "button"; b.className = "copy"; b.textContent = "Copy"; h.after(" ", b);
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
  if (calm) return;

  // the hookshot aims at the pointer, the forest moves a little, and a click fires
  const hero = $(".hero")[0], shot = $(".shot")[0];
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
      if (!here || document.hidden) return;
      const s = document.createElement("i");
      s.className = "star"; s.style.left = 20 + Math.random() * 70 + "%"; s.style.top = Math.random() * 25 + "%";
      hero.append(s); setTimeout(() => s.remove(), 1300);
    }, 5000);
  }
  $(".banner img").forEach(i => i.addEventListener("click", () => again(i, "again")));

  // the progress line draws itself, and the hookshot flies to where the port is now
  const lines = $(".journey");
  lines.forEach(j => j.classList.add("wait"));
  seen(lines, j => {
    j.classList.remove("wait");
    const li = [...j.children], to = li.findIndex(x => !x.classList.contains("works"));
    if (innerWidth <= 768 || to < 1) return;
    const i = new Image(34, 34), x = n => li[n].offsetLeft + li[n].offsetWidth / 2 - 17;
    i.src = base + "assets/logo-small.png"; i.alt = ""; i.className = "rider"; j.append(i);
    i.animate([{transform: `translateX(${x(0)}px) rotate(45deg)`}, {transform: `translateX(${x(to)}px) rotate(45deg)`}], {duration: 350 * to, delay: 250, easing: "cubic-bezier(.5,0,.3,1)", fill: "both"});
    addEventListener("resize", () => i.remove(), {once: true});
  });

  // numbers count up
  seen($(".tiles b"), b => {
    const end = +b.textContent.replace(/\D/g, ""), t0 = performance.now();
    (function f(t) { const p = Math.min(1, Math.max(0, t - t0) / 1100); b.textContent = Math.round(end * (1 - (1 - p) ** 3)).toLocaleString("en-US"); if (p < 1) requestAnimationFrame(f); })(t0);
  }, 1);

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
