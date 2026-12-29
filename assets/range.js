// Target practice: a 30 second game on one canvas. Nothing is sent anywhere; the best score stays in the browser.
(() => {
  const c = document.querySelector("#range"), g = c.getContext("2d"), btn = document.querySelector("#go"), say = document.querySelector("#score"), logo = new Image();
  logo.src = document.currentScript.src.replace(/range\.js.*/, "logo.webp");
  const TIME = 30, KEY = "yeetshot-range";
  let W, H, on = false, t0, last, aim = -Math.PI / 2, keys = {}, hook, targets, pops, score, streak, best = 0;
  try { best = +localStorage.getItem(KEY) || 0; } catch (e) {}
  const gun = () => [W / 2, H - 30], rnd = (a, b) => a + Math.random() * (b - a);
  const trees = Array.from({length: 26}, (_, i) => [i / 25, rnd(40, 110), rnd(18, 32)]);

  function size() {
    const d = Math.min(devicePixelRatio || 1, 2); W = c.clientWidth; H = c.clientHeight;
    c.width = W * d; c.height = H * d; g.setTransform(d, 0, 0, d, 0, 0); if (!on) draw();
  }
  function add() {
    const gold = Math.random() < .22, r = gold ? 13 : rnd(20, 30), left = Math.random() < .5, v = (gold ? rnd(120, 190) : rnd(45, 110)) * Math.min(1, W / 600 + .3);
    targets.push({gold, r, x: left ? -r : W + r, y: rnd(45, H * .58), v: left ? v : -v, p: rnd(0, 6)});
  }
  function start() {
    on = true; score = streak = 0; hook = null; targets = []; pops = []; keys = {}; t0 = last = performance.now();
    for (let i = 0; i < 4; i++) { add(); targets[i].x = rnd(40, W - 40); }
    btn.hidden = true; say.textContent = ""; c.focus({preventScroll: true}); requestAnimationFrame(tick);
  }
  function end() {
    on = false; const record = score > best;
    if (record) { best = score; try { localStorage.setItem(KEY, best); } catch (e) {} }
    say.textContent = `${score} points. ${record ? "Your new best!" : `Your best is ${best}.`}`;
    btn.textContent = "Play again"; draw();
    setTimeout(() => { btn.hidden = false; btn.focus({preventScroll: true}); }, 500);
  }
  function fire() { if (on && !hook) hook = {d: 0, out: true, a: aim, got: null}; }
  function tick(t) {
    const dt = Math.min(.05, (t - last) / 1000); last = t;
    if (keys.ArrowLeft) aim -= 1.8 * dt; if (keys.ArrowRight) aim += 1.8 * dt;
    aim = Math.max(-3, Math.min(-.14, aim));
    targets.forEach(o => { if (!o.held) { o.x += o.v * dt; o.p += 3 * dt; } });
    targets = targets.filter(o => !o.gone && o.x > -60 && o.x < W + 60);
    while (targets.length < 6) add();
    if (hook) {
      hook.d += (hook.out ? 1500 : -2100) * dt;
      const [gx, gy] = gun(), x = gx + Math.cos(hook.a) * hook.d, y = gy + Math.sin(hook.a) * hook.d;
      if (hook.out) {
        const o = targets.find(o => Math.hypot(o.x - x, o.y + Math.sin(o.p) * 6 - y) < o.r + 14);
        if (o) {
          o.held = true; hook.got = o; hook.out = false; streak++;
          const n = (o.gold ? 3 : 1) * Math.min(streak, 5); score += n; pops.push({x, y, n, t: 0});
        } else if (x < 0 || x > W || y < 0) { hook.out = false; streak = 0; }
      }
      if (hook.got) { hook.got.x = x; hook.got.y = y; hook.got.p = 0; }
      if (hook.d <= 0) { if (hook.got) hook.got.gone = true; hook = null; }
    }
    pops.forEach(p => p.t += dt); pops = pops.filter(p => p.t < .8);
    if (t - t0 >= TIME * 1000) return end();
    draw((TIME - (t - t0) / 1000)); requestAnimationFrame(tick);
  }
  function text(s, x, y, px, col, al = "left") { g.font = `800 ${px}px "Atkinson Hyperlegible Next",sans-serif`; g.textAlign = al; g.fillStyle = col; g.fillText(s, x, y); }
  function draw(left) {
    const [gx, gy] = gun();
    g.fillStyle = "#0f1c14"; g.fillRect(0, 0, W, H);
    g.fillStyle = "#14261a"; trees.forEach(([x, h, w]) => { g.beginPath(); g.moveTo(x * W, H - h - 30); g.lineTo(x * W + w, H); g.lineTo(x * W - w, H); g.fill(); });
    (targets || []).forEach(o => {
      const y = o.y + Math.sin(o.p) * 6;
      (o.gold ? [["#e3b451", 1], ["#ffe9a8", .55]] : [["#f2e3c6", 1], ["#a9573c", .75], ["#f2e3c6", .48], ["#a9573c", .22]]).forEach(([f, k]) => { g.fillStyle = f; g.beginPath(); g.arc(o.x, y, o.r * k, 0, 7); g.fill(); });
    });
    const a = hook ? hook.a : aim, d = hook ? hook.d : 0, x = gx + Math.cos(a) * d, y = gy + Math.sin(a) * d;
    if (hook) for (const [s, w] of [["#3a2118", 9], ["#d8bc8c", 4]]) { g.strokeStyle = s; g.lineWidth = w; g.lineCap = "round"; g.setLineDash([10, 12]); g.beginPath(); g.moveTo(gx, gy); g.lineTo(x, y); g.stroke(); g.setLineDash([]); }
    else if (on) { g.strokeStyle = "#f2e3c640"; g.lineWidth = 2; g.setLineDash([4, 10]); g.beginPath(); g.moveTo(gx, gy); g.lineTo(gx + Math.cos(a) * 200, gy + Math.sin(a) * 200); g.stroke(); g.setLineDash([]); }
    if (logo.complete) { g.save(); g.translate(x, y); g.rotate(a + Math.PI / 4); g.drawImage(logo, -34, -34, 68, 68); g.restore(); }
    if (score != null) {
      (pops || []).forEach(p => { g.globalAlpha = 1 - p.t / .8; text("+" + p.n, p.x, p.y - 20 - p.t * 50, 26, "#e3b451", "center"); g.globalAlpha = 1; });
      text(score, 16, 36, 28, "#f2e3c6"); if (on && streak > 1) text(`x${Math.min(streak, 5)}`, 16, 62, 20, "#e3b451");
    }
    if (left != null) text(Math.ceil(left) + " s", W - 16, 36, 28, left < 6 ? "#e3b451" : "#f2e3c6", "right");
  }
  const point = e => { const b = c.getBoundingClientRect(), [gx, gy] = gun(); aim = Math.atan2(Math.min(e.clientY - b.top - gy, -8), e.clientX - b.left - gx); };
  c.addEventListener("pointermove", point);
  c.addEventListener("pointerdown", e => { point(e); fire(); });
  c.addEventListener("keydown", e => { if (!on) return; if (/^Arrow(Left|Right)$/.test(e.key)) { keys[e.key] = 1; e.preventDefault(); } if (e.key === " ") { fire(); e.preventDefault(); } });
  addEventListener("keyup", e => delete keys[e.key]);
  btn.addEventListener("click", start); addEventListener("resize", size); logo.onload = () => on || draw();
  btn.hidden = false; size();
})();
