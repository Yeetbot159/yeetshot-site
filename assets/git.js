// The backup's page: its numbers come from status.txt, which the web host writes at each update
(() => {
  const $ = id => document.getElementById(id), el = (t, s, c) => { const e = document.createElement(t); if (s) e.textContent = s; if (c) e.className = c; return e; };
  const day = d => new Date(d).toLocaleDateString("en-GB", {day: "numeric", month: "long", year: "numeric"});
  const ago = d => {
    const m = Math.max(0, Math.round((Date.now() - new Date(d)) / 6e4)), say = (n, w) => `${n} ${w}${n === 1 ? "" : "s"} ago`;
    return m < 2 ? "just now" : m < 60 ? say(m, "minute") : m < 2880 ? say(Math.round(m / 60), "hour") : say(Math.round(m / 1440), "day");
  };
  const copy = $("copy");
  if (navigator.clipboard) {
    copy.hidden = false;
    copy.onclick = () => navigator.clipboard.writeText(document.querySelector(".clone").textContent).then(() => { copy.textContent = "Copied"; setTimeout(() => copy.textContent = "Copy the command", 2000); });
  }
  const list = (id, rows) => $(id).replaceChildren(...rows.map(([name, date, text]) => {
    const li = el("li"); li.append(el("code", name), " " + (text || "") + " ", el("span", ago(date), "small")); return li;
  }));
  fetch("status.txt", {cache: "no-cache"}).then(r => r.ok ? r.text() : Promise.reject()).then(t => {
    const rows = t.trim().split("\n").map(x => x.split("\t")), one = Object.fromEntries(rows), all = k => rows.filter(r => r[0] === k).map(r => r.slice(1));
    $("fresh").replaceChildren(el("strong", one.result === "ok" ? "Up to date. " : "GitHub did not answer the last time. "),
      `Last copied from GitHub ${ago(one.checked)}.` + (one.result === "ok" ? "" : " Everything up to then is here."));
    $("nums").replaceChildren(...[["commits", "commits"], ["branches", "branches"], ["tags", "tags"], ["size", "MB with all history"]].map(([k, name]) => {
      const d = el("li"); d.append(el("b", (k === "size" ? Math.round(one[k] / 1024) : +one[k]).toLocaleString("en-US")), el("span", name)); return d;
    }));
    $("nums").hidden = false;
    $("zip").textContent = `About ${Math.round(one.zip / 1024)} MB`;
    const c = one.codefloe;
    $("codefloe").textContent = c === "0" ? "Has every change that is here." : +c > 0 ? `${c} change${c === "1" ? "" : "s"} behind this copy.` : c === "ahead" ? "Not the same as this copy right now." : "";
    list("commits", all("commit").map(([h, d, ...s]) => [h, d, s.join(" ")]));
    list("branches", all("branch"));
  }).catch(() => $("commits").replaceChildren(el("li", "The list could not be loaded. Cloning may still work.")));
})();
