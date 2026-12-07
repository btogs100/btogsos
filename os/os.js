/* btogsOS on the web — a small working model of the btogsOS desktop.
   Window manager, dock, start menu, tray, a file system kept in the browser
   (localStorage), and working apps. No dependencies. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const el = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };
  const EMBED = new URLSearchParams(location.search).has("embed");
  const VERSION = "0.1.9";
  const store = {
    get(k, d) { try { const v = localStorage.getItem("btos-web:" + k); return v == null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("btos-web:" + k, JSON.stringify(v)); return true; } catch { return false; } },
    clear() { try { Object.keys(localStorage).filter(k => k.startsWith("btos-web:")).forEach(k => localStorage.removeItem(k)); } catch { /* ignore */ } },
  };
  const bus = new EventTarget();
  const emit = (n, d) => bus.dispatchEvent(new CustomEvent(n, { detail: d }));
  const on = (n, f) => bus.addEventListener(n, e => f(e.detail));

  /* ═══ icons (original, no third-party logos) ═══ */
  let gid = 0;
  const tile = (bg, glyph, bg2) => {
    const id = "t" + (gid++);
    return `<svg viewBox="0 0 48 48" aria-hidden="true"><defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${bg}"/><stop offset="1" stop-color="${bg2 || bg}"/></linearGradient></defs>
      <rect x="3" y="3" width="42" height="42" rx="10" fill="url(#${id})"/>${glyph}</svg>`;
  };
  const I = {
    browser: tile("#3B82C4", `<circle cx="24" cy="24" r="11" fill="none" stroke="#fff" stroke-width="2.4"/><path d="M13 24h22M24 13c-5 6-5 16 0 22M24 13c5 6 5 16 0 22" fill="none" stroke="#fff" stroke-width="2"/>`, "#1F5F9E"),
    files: tile("#FF8A33", `<path d="M12 17a2 2 0 0 1 2-2h7l3 3h10a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H14a2 2 0 0 1-2-2z" fill="#fff"/>`, "#E0620A"),
    terminal: tile("#3A3C41", `<path d="M14 18l7 6-7 6" fill="none" stroke="#2EC4D6" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><rect x="24" y="29" width="10" height="3" rx="1.5" fill="#FF7A1A"/>`, "#1E1F22"),
    editor: tile("#7E5BD6", `<path d="M14 16h20M14 22h20M14 28h12" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/><path d="M30 34l8-8 3 3-8 8h-3z" fill="#FFD27A"/>`, "#5A3DB0"),
    store: tile("#2EC4D6", `<path d="M15 20h18l-2 15H17z" fill="#fff"/><path d="M19 20a5 5 0 0 1 10 0" fill="none" stroke="#fff" stroke-width="2.4"/>`, "#16919F"),
    settings: tile("#6B6E74", `<circle cx="24" cy="24" r="5" fill="none" stroke="#fff" stroke-width="2.6"/><path d="M24 12v4M24 32v4M12 24h4M32 24h4M15.5 15.5l2.8 2.8M29.7 29.7l2.8 2.8M15.5 32.5l2.8-2.8M29.7 18.3l2.8-2.8" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>`, "#4D4F55"),
    monitor: tile("#4FB878", `<path d="M12 30l7-8 5 5 5-9 7 12" fill="none" stroke="#fff" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>`, "#2E8A55"),
    calc: tile("#E2A33A", `<rect x="15" y="12" width="18" height="24" rx="3" fill="#fff"/><rect x="18" y="15" width="12" height="5" rx="1" fill="#E2A33A"/><g fill="#A86A00"><circle cx="20" cy="25" r="1.6"/><circle cx="24" cy="25" r="1.6"/><circle cx="28" cy="25" r="1.6"/><circle cx="20" cy="30" r="1.6"/><circle cx="24" cy="30" r="1.6"/><circle cx="28" cy="30" r="1.6"/></g>`, "#C78720"),
    images: tile("#E5534B", `<rect x="13" y="15" width="22" height="18" rx="2" fill="#fff"/><path d="M15 31l6-7 4 4 3-3 5 6z" fill="#E5534B"/><circle cx="29" cy="20" r="2" fill="#E5534B"/>`, "#B83A33"),
    docs: tile("#C9CBCF", `<path d="M16 12h12l6 6v18H16z" fill="#fff"/><path d="M19 23h10M19 27h10M19 31h7" stroke="#9A9DA3" stroke-width="2"/>`, "#9A9DA3"),
    paint: tile("#F06292", `<path d="M14 34c4 0 6-2 6-5s-2-4-4-4-4 2-4 5c0 2-1 3-2 4h4z" fill="#fff"/><path d="M20 27l12-13 3 3-13 12z" fill="#FFE082"/>`, "#C2185B"),
    mines: tile("#546E7A", `<circle cx="24" cy="25" r="8" fill="#1E1F22"/><path d="M24 13v6M24 31v6M12 25h6M30 25h6M16 17l4 4M28 29l4 4M16 33l4-4M28 21l4-4" stroke="#1E1F22" stroke-width="2.6" stroke-linecap="round"/><circle cx="21" cy="22" r="2" fill="#fff"/>`, "#37474F"),
    welcome: tile("#FF7A1A", `<path d="M17 20l7 6-7 6" fill="none" stroke="#1E1F22" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/><rect x="25" y="29" width="8" height="3" rx="1.5" fill="#1E1F22"/><path d="M33 3l12 12H36a3 3 0 0 1-3-3z" fill="#2EC4D6"/>`, "#E0620A"),
    install: tile("#2A2C30", `<rect x="13" y="13" width="9" height="9" rx="2" fill="#FF7A1A"/><rect x="26" y="13" width="9" height="9" rx="2" fill="#2EC4D6"/><rect x="13" y="26" width="9" height="9" rx="2" fill="#2EC4D6"/><path d="M30.5 26v9M26.5 31l4 4 4-4" stroke="#FF7A1A" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>`, "#1E1F22"),
    launcher: `<img src="../assets/launcher.svg" alt="">`,
    grid: `<svg viewBox="0 0 48 48" aria-hidden="true"><g fill="currentColor">${[0, 1, 2].map(r => [0, 1, 2].map(c =>
      `<rect x="${9 + c * 11}" y="${9 + r * 11}" width="8" height="8" rx="2" ${r === 1 && c === 1 ? 'fill="#FF7A1A"' : ""}/>`).join("")).join("")}</g></svg>`,
    folder: `<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M5 12a3 3 0 0 1 3-3h11l4 4h17a3 3 0 0 1 3 3v3H5z" fill="#C4560A"/><rect x="5" y="16" width="38" height="24" rx="3" fill="#FF7A1A"/><rect x="5" y="16" width="38" height="3" fill="#FF9447"/></svg>`,
    sfolder: `<svg viewBox="0 0 48 48"><path d="M5 12a3 3 0 0 1 3-3h11l4 4h17a3 3 0 0 1 3 3v21a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3z" fill="#FF7A1A"/></svg>`,
    home: `<svg viewBox="0 0 48 48"><path d="M8 22L24 8l16 14v18H8z" fill="#FF7A1A"/><rect x="20" y="28" width="8" height="12" fill="#1E1F22" opacity=".5"/></svg>`,
    disk: `<svg viewBox="0 0 48 48"><rect x="6" y="14" width="36" height="20" rx="4" fill="#9A9DA3"/><circle cx="35" cy="24" r="2.5" fill="#4FB878"/></svg>`,
    textfile: `<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M12 5h17l9 9v29H12z" fill="#E2E3E5"/><path d="M29 5v9h9" fill="#B9BBBF"/><path d="M17 22h16M17 27h16M17 32h11" stroke="#7E5BD6" stroke-width="2.2"/></svg>`,
    wifi: `<svg viewBox="0 0 16 16"><path d="M1.5 6a9.5 9.5 0 0 1 13 0M4 8.7a6 6 0 0 1 8 0M6.4 11.2a2.6 2.6 0 0 1 3.2 0" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="8" cy="13.4" r="1.1" fill="currentColor"/></svg>`,
    vol: `<svg viewBox="0 0 16 16"><path d="M2 6h3l4-3v10L5 10H2z" fill="currentColor"/><path d="M11 5.5a4 4 0 0 1 0 5M12.8 3.6a6.5 6.5 0 0 1 0 8.8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>`,
    mute: `<svg viewBox="0 0 16 16"><path d="M2 6h3l4-3v10L5 10H2z" fill="currentColor"/><path d="M11 6l4 4M15 6l-4 4" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>`,
    bat: `<svg viewBox="0 0 16 16"><rect x="1.5" y="4.5" width="12" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.3"/><rect x="3" y="6" width="7" height="4" rx=".5" fill="currentColor"/><rect x="14" y="6.5" width="1.3" height="3" rx=".5" fill="currentColor"/></svg>`,
    min: `<svg viewBox="0 0 12 12"><path d="M2 6.5h8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>`,
    max: `<svg viewBox="0 0 12 12"><rect x="2" y="2" width="8" height="8" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>`,
    close: `<svg viewBox="0 0 12 12"><path d="M2.5 2.5l7 7M9.5 2.5l-7 7" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>`,
  };

  /* ═══ settings ═══ */
  const PRESETS = {
    btogsos: { name: "btogsOS", desc: "Floating dock, centred", dock: "bottom", radius: 8, indicator: "dot", color: "duo", tray: "dock", divider: true, launcher: "start", launcherIcon: "launcher", menu: "compact", small: false },
    windows: { name: "Windows-style", desc: "Full-width bar, sharp", dock: "fill-bottom", radius: 0, indicator: "line", color: "duo", tray: "dock", divider: false, launcher: "start", launcherIcon: "launcher", menu: "compact", small: true },
    macos: { name: "macOS-style", desc: "Rounded dock, grid launcher", dock: "bottom", radius: 14, indicator: "dot", color: "neutral", tray: "floating", divider: false, launcher: "start", launcherIcon: "grid", menu: "grid", small: false },
    ubuntu: { name: "Ubuntu-style", desc: "Dock on the left", dock: "fill-left", radius: 0, indicator: "dot", color: "duo", tray: "floating", divider: false, launcher: "end", launcherIcon: "grid", menu: "grid", small: false },
  };
  const WALLS = {
    glow: { name: "Ember (default)", dark: "url('../assets/wall-dark.jpg')", light: "url('../assets/wall-light.jpg')" },
    tide: { name: "Tide", dark: "radial-gradient(1200px 700px at 15% 110%, rgba(46,196,214,.35), transparent 70%), radial-gradient(900px 600px at 95% -10%, rgba(255,122,26,.18), transparent 70%), #17181b",
      light: "radial-gradient(1200px 700px at 15% 110%, rgba(10,115,128,.22), transparent 70%), radial-gradient(900px 600px at 95% -10%, rgba(224,98,10,.14), transparent 70%), #f1efec" },
    plain: { name: "Plain", dark: "#1E1F22", light: "#F4F3F1" },
  };
  const DEFAULTS = { preset: "btogsos", menu: "compact", mode: "dark", buttons: "right", effects: true, wallpaper: "glow", volume: 70, muted: false, installed: [] };
  let S = Object.assign({}, DEFAULTS, store.get("settings", {}));
  const set = (k, v) => { S[k] = v; store.set("settings", S); applySettings(); emit("settings", k); };

  /* ═══ file system (kept in localStorage) ═══ */
  const HOME = "/home/btogsos";
  const T = (text) => ({ t: "f", text });
  const D = (c = {}) => ({ t: "d", c });
  function defaultFS() {
    return D({
      home: D({ btogsos: D({
        Desktop: D(),
        Documents: D({
          "welcome.txt": T("Welcome to btogsOS on the web.\n\nThis is a small working model of the btogsOS desktop running in your browser.\nEverything you make here (files, settings, installed apps) stays in this browser only.\n\nThings to try:\n  - Open the Terminal and type  help\n  - btosctl preset macos   (or windows, ubuntu, btogsos)\n  - Right-click the desktop\n  - Install Paint or Mines from Discover\n  - Edit this file and press Ctrl+S\n"),
          "todo.txt": T("- try the four dock layouts\n- write the ISO to a USB stick\n- boot it with Secure Boot on\n"),
        }),
        Downloads: D(),
        Music: D(),
        Pictures: D({
          "Ember.jpg": { t: "f", src: "../assets/wall-dark.jpg" },
          "Ember light.jpg": { t: "f", src: "../assets/wall-light.jpg" },
          "Welcome screen.jpg": { t: "f", src: "../assets/welcome.jpg" },
        }),
        Videos: D(),
      }) }),
      etc: D({ "os-release": T(`PRETTY_NAME="btogsOS ${VERSION}"\nNAME="btogsOS"\nVERSION_ID="${VERSION}"\nID=btogsos\nID_LIKE=debian\nHOME_URL="https://btogs100.github.io/btogsos/"\n`), hostname: T("btogsos\n") }),
      usr: D({ bin: D(), share: D() }),
      tmp: D(),
    });
  }
  let FS = store.get("fs", null) || defaultFS();
  const fs = {
    norm(p, cwd = HOME) {
      p = String(p || "").trim();
      if (p === "~" || p.startsWith("~/")) p = HOME + p.slice(1);
      if (!p.startsWith("/")) p = cwd.replace(/\/$/, "") + "/" + p;
      const out = [];
      for (const part of p.split("/")) {
        if (!part || part === ".") continue;
        if (part === "..") out.pop(); else out.push(part);
      }
      return "/" + out.join("/");
    },
    node(p) {
      let n = FS;
      for (const part of p.split("/").filter(Boolean)) {
        if (!n || n.t !== "d" || !(part in n.c)) return null;
        n = n.c[part];
      }
      return n;
    },
    parent: p => p.replace(/\/[^/]*$/, "") || "/",
    base: p => p.split("/").filter(Boolean).pop() || "/",
    pretty: p => (p === HOME ? "~" : p.startsWith(HOME + "/") ? "~" + p.slice(HOME.length) : p),
    list(p) {
      const n = fs.node(p);
      if (!n) throw new Error("No such file or directory");
      if (n.t !== "d") throw new Error("Not a directory");
      return Object.keys(n.c).sort((a, b) => (n.c[b].t === "d") - (n.c[a].t === "d") || a.localeCompare(b, undefined, { numeric: true, sensitivity: "base" }))
        .map(name => ({ name, node: n.c[name], path: (p === "/" ? "" : p) + "/" + name }));
    },
    dirOf(p) {
      const d = fs.node(fs.parent(p));
      if (!d || d.t !== "d") throw new Error("No such file or directory");
      const name = fs.base(p);
      if (!name || name === "/" || /[\\]/.test(name)) throw new Error("Invalid name");
      return [d, name];
    },
    mkdir(p) { const [d, name] = fs.dirOf(p); if (name in d.c) throw new Error("File exists"); d.c[name] = D(); fs.save(); },
    write(p, data, append = false) {
      const [d, name] = fs.dirOf(p);
      const cur = d.c[name];
      if (cur && cur.t === "d") throw new Error("Is a directory");
      if (append && cur && "text" in cur) cur.text += data.text || "";
      else d.c[name] = Object.assign({ t: "f" }, data);
      fs.save();
    },
    rm(p) { const [d, name] = fs.dirOf(p); if (!(name in d.c)) throw new Error("No such file or directory"); delete d.c[name]; fs.save(); },
    move(from, to) {
      const [d1, n1] = fs.dirOf(from), node = d1.c[n1];
      if (!node) throw new Error("No such file or directory");
      let target = to; const tn = fs.node(to);
      if (tn && tn.t === "d") target = (to === "/" ? "" : to) + "/" + n1;
      if ((target + "/").startsWith(from + "/")) throw new Error("Can't move a folder into itself");
      const [d2, n2] = fs.dirOf(target);
      if (n2 in d2.c) throw new Error("File exists");
      d2.c[n2] = node; delete d1.c[n1]; fs.save();
    },
    save() {
      if (!store.set("fs", FS)) notify("Storage full", "This browser's storage is full; recent changes may not be kept after reloading.", I.files);
      emit("fs");
    },
    isImage: n => n && n.t === "f" && "src" in n,
  };

  /* ═══ desktop, notifications ═══ */
  const desk = $("#desktop");
  const winLayer = $("#windows");
  const dockEl = $("#dock");
  const trayWidget = $("#trayWidget");
  const menuEl = $("#menu");
  function notify(title, text, icon = I.welcome) {
    const t = el(`<div class="toast glass">${icon}<div><b>${esc(title)}</b>${esc(text)}</div></div>`);
    $("#toasts").appendChild(t);
    setTimeout(() => t.remove(), 4500);
  }

  /* ═══ window manager ═══ */
  const WM = {
    z: 100, seq: 0, wins: [], focused: null,
    workArea() {
      const p = PRESETS[S.preset], r = dockEl.getBoundingClientRect();
      const W = innerWidth, H = innerHeight;
      if (p.dock === "fill-left") return { x: r.width, y: 0, w: W - r.width, h: H };
      if (p.dock === "fill-bottom") return { x: 0, y: 0, w: W, h: H - r.height };
      return { x: 0, y: 0, w: W, h: H - r.height - 20 };
    },
    open(appId, arg) {
      const app = APPS[appId];
      if (!app || (app.installable && !S.installed.includes(appId))) return null;
      if (app.single) {
        const ex = WM.wins.find(w => w.app === appId);
        if (ex) { WM.restore(ex); if (app.onArg) app.onArg(ex, arg); return ex; }
      }
      const area = WM.workArea();
      const w = { id: ++WM.seq, app: appId, max: false, prev: null, timers: [], cleanup: [] };
      const width = Math.min(app.w || 600, area.w - 30), height = Math.min(app.h || 400, area.h - 30);
      const n = WM.wins.length % 8;
      const x = Math.max(area.x + 10, Math.min(area.x + (area.w - width) / 2 - 120 + n * 34, area.x + area.w - width - 10));
      const y = Math.max(area.y + 10, Math.min(area.y + (area.h - height) / 2 - 80 + n * 30, area.y + area.h - height - 10));
      w.el = el(`<section class="win opening" role="dialog" aria-label="${esc(app.name)}">
        <div class="titlebar"><span class="lslot"></span><span class="ticon">${app.icon}</span><span class="title"></span><span class="rslot"></span></div>
        <div class="wbody"></div><div class="shield"></div><div class="grip" aria-hidden="true"></div></section>`);
      Object.assign(w.el.style, { left: x + "px", top: y + "px", width: width + "px", height: height + "px" });
      w.body = $(".wbody", w.el);
      w.setTitle = t => { $(".title", w.el).textContent = t; w.title = t; };
      w.setTitle(app.title || app.name);
      w.every = (ms, f) => w.timers.push(setInterval(f, ms));
      winLayer.appendChild(w.el);
      WM.wins.push(w);
      WM.decorate(w);
      WM.wire(w);
      try { app.mount(w, arg); } catch (e) { w.body.innerHTML = `<div class="note">This app hit an error: ${esc(e.message)}</div>`; console.error(e); }
      WM.focus(w);
      setTimeout(() => w.el.classList.remove("opening"), 200);
      return w;
    },
    decorate(w) {
      const order = S.buttons === "right" ? ["min", "max", "close"] : ["close", "min", "max"];
      const labels = { min: "Minimise", max: "Maximise", close: "Close" };
      const html = `<span class="wbtns">${order.map(b => `<button class="wb ${b}" data-wb="${b}" title="${labels[b]}" aria-label="${labels[b]}">${I[b]}</button>`).join("")}</span>`;
      $(".lslot", w.el).innerHTML = S.buttons === "left" ? html : "";
      $(".rslot", w.el).innerHTML = S.buttons === "right" ? html : "";
      $$("[data-wb]", w.el).forEach(b => b.addEventListener("click", e => {
        e.stopPropagation();
        ({ min: () => WM.minimize(w), max: () => WM.toggleMax(w), close: () => WM.close(w) })[b.dataset.wb]();
      }));
    },
    wire(w) {
      w.el.addEventListener("pointerdown", () => WM.focus(w), true);
      const bar = $(".titlebar", w.el);
      bar.addEventListener("dblclick", e => { if (!e.target.closest(".wb")) WM.toggleMax(w); });
      bar.addEventListener("pointerdown", e => {
        if (e.button !== 0 || e.target.closest(".wb")) return;
        const start = { x: e.clientX, y: e.clientY };
        let ox = w.el.offsetLeft, oy = w.el.offsetTop, moved = false;
        bar.setPointerCapture(e.pointerId);
        const move = ev => {
          const dx = ev.clientX - start.x, dy = ev.clientY - start.y;
          if (!moved && Math.hypot(dx, dy) < 4) return;
          if (!moved) {
            moved = true; document.body.classList.add("dragging");
            if (w.max) { // pull a maximised window off the top: restore under the pointer
              const r = w.prev; WM.unmax(w);
              ox = Math.max(0, start.x - r.w * ((start.x - 0) / innerWidth)); oy = 0;
              w.el.style.left = ox + "px"; w.el.style.top = oy + "px";
            }
          }
          w.el.style.left = Math.max(-w.el.offsetWidth + 80, Math.min(innerWidth - 80, ox + dx)) + "px";
          w.el.style.top = Math.max(0, Math.min(innerHeight - 40, oy + dy)) + "px";
        };
        const up = () => {
          bar.removeEventListener("pointermove", move); bar.removeEventListener("pointerup", up); bar.removeEventListener("pointercancel", up);
          document.body.classList.remove("dragging");
          if (moved && w.el.offsetTop <= 0 && !w.max) WM.toggleMax(w); // drag to the top edge = maximise
        };
        bar.addEventListener("pointermove", move); bar.addEventListener("pointerup", up); bar.addEventListener("pointercancel", up);
      });
      const grip = $(".grip", w.el);
      grip.addEventListener("pointerdown", e => {
        e.stopPropagation(); grip.setPointerCapture(e.pointerId);
        const sx = e.clientX, sy = e.clientY, sw = w.el.offsetWidth, sh = w.el.offsetHeight;
        document.body.classList.add("dragging");
        const move = ev => {
          w.el.style.width = Math.max(240, Math.min(innerWidth - w.el.offsetLeft, sw + ev.clientX - sx)) + "px";
          w.el.style.height = Math.max(140, Math.min(innerHeight - w.el.offsetTop, sh + ev.clientY - sy)) + "px";
        };
        const up = () => { grip.removeEventListener("pointermove", move); grip.removeEventListener("pointerup", up); document.body.classList.remove("dragging"); };
        grip.addEventListener("pointermove", move); grip.addEventListener("pointerup", up);
      });
    },
    focus(w) {
      if (WM.focused === w && !w.el.classList.contains("min")) return;
      WM.focused = w;
      WM.wins.forEach(x => x.el.classList.toggle("focused", x === w));
      w.el.style.zIndex = ++WM.z;
      renderDock();
    },
    restore(w) { w.el.classList.remove("min"); WM.focus(w); },
    minimize(w) {
      w.el.classList.add("min");
      if (WM.focused === w) {
        WM.focused = null;
        const next = WM.wins.filter(x => !x.el.classList.contains("min")).sort((a, b) => b.el.style.zIndex - a.el.style.zIndex)[0];
        if (next) WM.focus(next); else renderDock();
      }
    },
    toggleMax(w) {
      if (w.max) return WM.unmax(w);
      w.prev = { x: w.el.offsetLeft, y: w.el.offsetTop, w: w.el.offsetWidth, h: w.el.offsetHeight };
      w.max = true; w.el.classList.add("max"); WM.fit(w);
    },
    unmax(w) {
      const r = w.prev || { x: 60, y: 40, w: 600, h: 400 };
      w.max = false; w.el.classList.remove("max");
      Object.assign(w.el.style, { left: r.x + "px", top: r.y + "px", width: r.w + "px", height: r.h + "px" });
    },
    fit(w) {
      const a = WM.workArea();
      Object.assign(w.el.style, { left: a.x + "px", top: a.y + "px", width: a.w + "px", height: a.h + "px" });
    },
    async close(w) {
      const app = APPS[w.app];
      if (app.beforeClose && !(await app.beforeClose(w))) return;
      w.timers.forEach(clearInterval); w.cleanup.forEach(f => f());
      w.el.remove();
      WM.wins = WM.wins.filter(x => x !== w);
      if (WM.focused === w) {
        WM.focused = null;
        const next = WM.wins.filter(x => !x.el.classList.contains("min")).sort((a, b) => b.el.style.zIndex - a.el.style.zIndex)[0];
        if (next) WM.focus(next);
      }
      renderDock();
    },
    of: appId => WM.wins.filter(w => w.app === appId),
    closeAll() { [...WM.wins].forEach(w => { w.timers.forEach(clearInterval); w.cleanup.forEach(f => f()); w.el.remove(); }); WM.wins = []; WM.focused = null; },
  };
  addEventListener("resize", () => {
    WM.wins.forEach(w => {
      if (w.max) WM.fit(w);
      w.el.style.left = Math.max(-w.el.offsetWidth + 80, Math.min(innerWidth - 80, w.el.offsetLeft)) + "px";
      w.el.style.top = Math.max(0, Math.min(innerHeight - 40, w.el.offsetTop)) + "px";
    });
  });

  /* small dialogs inside a window */
  function ask(w, label, value = "", okText = "OK") {
    return new Promise(res => {
      const d = el(`<div class="inline-dlg"><form><b>${esc(label)}</b><input class="field" value="${esc(value)}" spellcheck="false">
        <div class="btns"><button type="button" class="tbtn" data-x>Cancel</button><button class="tbtn primary">${esc(okText)}</button></div></form></div>`);
      w.body.appendChild(d);
      const inp = $("input", d);
      setTimeout(() => { inp.focus(); const dot = value.lastIndexOf("."); inp.setSelectionRange(0, dot > 0 ? dot : value.length); }, 20);
      const done = v => { d.remove(); res(v); };
      $("form", d).addEventListener("submit", e => { e.preventDefault(); done(inp.value.trim() || null); });
      $("[data-x]", d).addEventListener("click", () => done(null));
      d.addEventListener("keydown", e => { if (e.key === "Escape") { e.stopPropagation(); done(null); } });
    });
  }
  function confirmIn(w, text, okText = "OK") {
    return new Promise(res => {
      const d = el(`<div class="inline-dlg"><form><b>${esc(text)}</b>
        <div class="btns"><button type="button" class="tbtn" data-x>Cancel</button><button class="tbtn primary">${esc(okText)}</button></div></form></div>`);
      w.body.appendChild(d);
      setTimeout(() => $(".primary", d).focus(), 20);
      const done = v => { d.remove(); res(v); };
      $("form", d).addEventListener("submit", e => { e.preventDefault(); done(true); });
      $("[data-x]", d).addEventListener("click", () => done(false));
      d.addEventListener("keydown", e => { if (e.key === "Escape") { e.stopPropagation(); done(false); } });
    });
  }

  /* ═══ popups: context menus and tray panels ═══ */
  let pop = null;
  function closePop() { if (pop) { pop.el.remove(); if (pop.opener) pop.opener.classList.remove("open"); pop = null; } }
  function openPop(html, anchor, opener, cls = "") {
    closePop();
    const p = el(`<div class="pop glass ${cls}">${html}</div>`);
    document.body.appendChild(p);
    const r = p.getBoundingClientRect();
    let x, y;
    if (anchor instanceof Element) {
      const a = anchor.getBoundingClientRect();
      const left = PRESETS[S.preset].dock === "fill-left" && dockEl.contains(anchor);
      const top = trayWidget.contains(anchor);
      if (left) { x = a.right + 8; y = a.top; }
      else if (top) { x = a.right - r.width; y = a.bottom + 8; }
      else { x = a.left + a.width / 2 - r.width / 2; y = a.top - r.height - 8; }
    } else { x = anchor.x; y = anchor.y; }
    p.style.left = Math.max(6, Math.min(innerWidth - r.width - 6, x)) + "px";
    p.style.top = Math.max(6, Math.min(innerHeight - r.height - 6, y)) + "px";
    if (opener) opener.classList.add("open");
    pop = { el: p, opener };
    return p;
  }
  function contextMenu(items, at) {
    const p = openPop(items.map(i => i === "-" ? "<hr>" : `<button data-i="${esc(i.label)}">${esc(i.label)}</button>`).join(""), at, null, "cmenu");
    items.filter(i => i !== "-").forEach(i => $(`[data-i="${CSS.escape(i.label)}"]`, p).addEventListener("click", () => { closePop(); i.run(); }));
  }

  /* ═══ dock ═══ */
  const PINNED = ["files", "browser", "terminal", "editor", "store", "settings"];
  function renderDock() {
    const p = PRESETS[S.preset];
    dockEl.className = `dock glass ${p.dock} ${p.indicator === "line" ? "line" : ""} ${p.color === "neutral" ? "neutral" : ""} ${p.small ? "small" : ""}`;
    document.body.style.setProperty("--radius", p.radius + "px");
    const running = [...new Set(WM.wins.map(w => w.app))];
    const ids = PINNED.concat(running.filter(a => !PINNED.includes(a)));
    const active = WM.focused && WM.focused.app;
    const launcher = `<button class="di" data-launcher title="Applications" aria-label="Applications">${p.launcherIcon === "grid" ? I.grid : I.launcher}</button>`;
    const apps = ids.map(id => `<button class="di ${active === id ? "active" : ""}" data-app="${id}" title="${esc(APPS[id].name)}" aria-label="${esc(APPS[id].name)}">${APPS[id].icon}${running.includes(id) ? '<span class="dot"></span>' : ""}</button>`).join("");
    const tray = `<div class="tray"><button class="tb" data-tray="net" title="Network" aria-label="Network">${I.wifi}</button>
      <button class="tb" data-tray="vol" title="Volume" aria-label="Volume">${S.muted || S.volume === 0 ? I.mute : I.vol}</button>
      <button class="tb" data-tray="bat" title="Battery" aria-label="Battery">${I.bat}</button>
      <button class="tb clock" data-tray="clock" data-clock aria-label="Clock and calendar"></button></div>`;
    let html;
    if (p.dock === "fill-left") html = apps + '<span class="spacer"></span>' + launcher;
    else if (p.dock === "fill-bottom") html = launcher + apps + '<span class="spacer"></span>' + (p.tray === "dock" ? tray : "");
    else html = launcher + apps + (p.tray === "dock" ? (p.divider ? '<span class="divider"></span>' : "") + tray : "");
    dockEl.innerHTML = html;
    trayWidget.hidden = p.tray !== "floating";
    trayWidget.innerHTML = p.tray === "floating" ? tray : "";
    $$("[data-app]", dockEl).forEach(b => {
      b.addEventListener("click", () => dockClick(b.dataset.app));
      b.addEventListener("contextmenu", e => {
        e.preventDefault();
        const id = b.dataset.app, ws = WM.of(id);
        const items = [{ label: "New window", run: () => WM.open(id) }];
        if (ws.length) items.push("-", { label: ws.length > 1 ? `Close ${ws.length} windows` : "Close window", run: () => ws.forEach(w => WM.close(w)) });
        contextMenu(items, b);
      });
    });
    $("[data-launcher]", dockEl).addEventListener("click", () => (menuEl.hidden ? openMenu() : closeMenu()));
    $$("[data-tray]").forEach(b => b.addEventListener("click", () => trayPanel(b.dataset.tray, b)));
    tick();
  }
  function dockClick(id) {
    const ws = WM.of(id);
    if (!ws.length) return WM.open(id);
    const top = ws.sort((a, b) => b.el.style.zIndex - a.el.style.zIndex)[0];
    if (WM.focused && WM.focused.app === id && !WM.focused.el.classList.contains("min")) {
      // already in front: cycle to the next window of the app, or minimise if it's the only one
      if (ws.length > 1) { const bottom = ws[ws.length - 1]; WM.restore(bottom); } else WM.minimize(WM.focused);
    } else WM.restore(top);
  }
  function tick() {
    const now = new Date();
    const full = PRESETS[S.preset].dock === "fill-bottom";
    $$("[data-clock]").forEach(c => {
      c.innerHTML = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) + (full ? `<small>${now.toLocaleDateString()}</small>` : "");
    });
  }
  setInterval(tick, 10000);

  function trayPanel(kind, btn) {
    if (pop && pop.opener === btn) return closePop();
    if (kind === "clock") {
      const now = new Date(), y = now.getFullYear(), m = now.getMonth();
      const first = (new Date(y, m, 1).getDay() + 6) % 7, days = new Date(y, m + 1, 0).getDate();
      let cells = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"].map(d => `<b>${d}</b>`).join("") + "<span></span>".repeat(first);
      for (let d = 1; d <= days; d++) cells += `<span class="${d === now.getDate() ? "today" : ""}">${d}</span>`;
      openPop(`<h4>${now.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric", year: "numeric" })}</h4><div class="cal">${cells}</div>`, btn, btn);
    } else if (kind === "vol") {
      const p = openPop(`<h4>Volume</h4><div class="row"><input type="range" min="0" max="100" value="${S.volume}" aria-label="Volume"><b data-v>${S.volume}%</b></div>
        <div class="row"><span>Mute</span><button class="switch ${S.muted ? "on" : ""}" data-mute aria-label="Mute"></button></div>`, btn, btn);
      const r = $("input", p);
      r.addEventListener("input", () => { S.volume = +r.value; $("[data-v]", p).textContent = r.value + "%"; store.set("settings", S); });
      r.addEventListener("change", () => renderDock());
      $("[data-mute]", p).addEventListener("click", e => { S.muted = !S.muted; e.currentTarget.classList.toggle("on", S.muted); store.set("settings", S); renderDock(); });
    } else if (kind === "net") {
      openPop(`<h4>Networks</h4><div class="row"><span>${I.wifi} btogs-home</span><small style="color:var(--focus)">Connected</small></div>
        <div class="row"><span>${I.wifi} Neighbour-5G</span><small>Secured</small></div><div class="row"><span>${I.wifi} CoffeeShop</span><small>Open</small></div>`, btn, btn);
    } else if (kind === "bat") {
      const p = openPop(`<h4>Battery</h4><div class="row"><span>87%, plugged in</span></div><div class="row"><button class="tbtn" data-ps>Power settings…</button></div>`, btn, btn);
      $("[data-ps]", p).addEventListener("click", () => { closePop(); WM.open("settings", "about"); });
    }
  }

  /* ═══ start menu ═══ */
  function menuApps() { return Object.keys(APPS).filter(id => !APPS[id].hidden && (!APPS[id].installable || S.installed.includes(id))); }
  function openMenu() {
    closePop();
    const style = S.menu, p = PRESETS[S.preset];
    menuEl.className = `menu glass ${style}`;
    menuEl.removeAttribute("style");
    const appBtn = id => `<button class="app-i" data-open="${id}">${APPS[id].icon}<span>${esc(APPS[id].name)}</span></button>`;
    const power = `<button data-pw="sleep" title="Sleep">⏾ Sleep</button><button data-pw="restart" title="Restart">↻ Restart</button><button data-pw="off" title="Shut down">⏻ Shut down</button>`;
    const all = menuApps().sort((a, b) => APPS[a].name.localeCompare(APPS[b].name));
    if (style === "compact") {
      menuEl.innerHTML = `<label class="search"><input placeholder="Search…" aria-label="Search applications" autocomplete="off"></label>
        <div class="scroll" style="display:flex;flex-direction:column"><div class="sect">Pinned</div><div class="apps">${PINNED.map(appBtn).join("")}</div>
        <div class="sect">All applications</div><div class="apps" data-all>${all.map(appBtn).join("")}</div></div>
        <div class="power"><span class="user"><span class="avatar">B</span>btogsos</span>${power}</div>`;
    } else if (style === "grid") {
      menuEl.innerHTML = `<label class="search"><input placeholder="Search applications" aria-label="Search applications" autocomplete="off"></label>
        <div class="apps" data-all>${all.map(appBtn).join("")}</div><div class="gpower">${power.replace(/<button /g, '<button class="pw" ')}</div>`;
    } else {
      menuEl.innerHTML = all.map(id => `<button class="row" data-open="${id}">${APPS[id].icon}${esc(APPS[id].name)}</button>`).join("") +
        `<hr><button class="row" data-pw="sleep">⏾ Sleep</button><button class="row" data-pw="restart">↻ Restart</button><button class="row" data-pw="off">⏻ Shut down</button>`;
    }
    if (style !== "grid") {
      const dr = dockEl.getBoundingClientRect(), lb = $("[data-launcher]", dockEl).getBoundingClientRect();
      menuEl.style.visibility = "hidden"; menuEl.hidden = false;
      const mw = menuEl.offsetWidth, mh = menuEl.offsetHeight;
      if (p.dock === "fill-left") { menuEl.style.left = dr.right + 6 + "px"; menuEl.style.top = Math.max(6, Math.min(lb.top, innerHeight - mh - 6)) + "px"; }
      else {
        menuEl.style.left = Math.max(6, Math.min(lb.left, innerWidth - mw - 6)) + "px";
        menuEl.style.top = Math.max(6, dr.top - mh - 6) + "px";
      }
      menuEl.style.visibility = "";
    }
    menuEl.hidden = false;
    $("[data-launcher]", dockEl).classList.add("open");
    $$("[data-open]", menuEl).forEach(b => b.addEventListener("click", () => { closeMenu(); WM.open(b.dataset.open); }));
    $$("[data-pw]", menuEl).forEach(b => b.addEventListener("click", () => { closeMenu(); power(b.dataset.pw); }));
    const input = $("input", menuEl);
    if (input) {
      input.addEventListener("input", () => filterMenu(input.value));
      input.addEventListener("keydown", e => {
        if (e.key === "Enter") { const f = $(".first", menuEl) || $("[data-open]:not([hidden])", menuEl); if (f) f.click(); }
      });
      input.focus({ preventScroll: true });
    }
  }
  function filterMenu(q) {
    q = q.trim().toLowerCase();
    $$(".sect", menuEl).forEach(s => { s.hidden = !!q; });
    const pinnedBox = $(".apps:not([data-all])", menuEl); if (pinnedBox) pinnedBox.hidden = !!q;
    let first = null;
    $$("[data-all] [data-open]", menuEl).forEach(b => {
      const a = APPS[b.dataset.open];
      const hit = !q || (a.name + " " + (a.keywords || "")).toLowerCase().includes(q);
      b.hidden = !hit; b.classList.remove("first");
      if (hit && q && !first) first = b;
    });
    if (first) first.classList.add("first");
    const box = $("[data-all]", menuEl); $(".empty", box)?.remove();
    if (q && !first) box.appendChild(el(`<div class="empty">No applications match “${esc(q)}”</div>`));
  }
  function closeMenu() {
    if (menuEl.hidden) return;
    menuEl.hidden = true; menuEl.innerHTML = "";
    $("[data-launcher]", dockEl)?.classList.remove("open");
  }

  /* One place that closes the menu and popups: any press outside them (dock apps,
     windows, the desktop, the tray, the fullscreen grid's empty space), Escape,
     or launching something. */
  document.addEventListener("pointerdown", e => {
    const t = e.target;
    if (!menuEl.hidden) {
      const inMenu = menuEl.contains(t) && (menuEl.className.includes("grid") ? t.closest("button, .search") : true);
      if (!inMenu && !t.closest("[data-launcher]")) closeMenu();
    }
    if (pop && !pop.el.contains(t) && !(pop.opener && pop.opener.contains(t))) closePop();
  }, true);
  window.addEventListener("blur", () => { closePop(); });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") { closePop(); closeMenu(); }
    if (e.altKey && e.key === "F1") { e.preventDefault(); menuEl.hidden ? openMenu() : closeMenu(); }
    if (e.ctrlKey && e.altKey && (e.key === "t" || e.key === "T")) { e.preventDefault(); WM.open("terminal"); }
  });
  desk.addEventListener("contextmenu", e => {
    if (e.target !== desk && e.target !== winLayer) return;
    e.preventDefault();
    contextMenu([
      { label: "Open Terminal", run: () => WM.open("terminal") },
      { label: "Open Files", run: () => WM.open("files") },
      "-",
      { label: S.mode === "dark" ? "Switch to light mode" : "Switch to dark mode", run: () => set("mode", S.mode === "dark" ? "light" : "dark") },
      { label: "Change wallpaper…", run: () => WM.open("settings", "appearance") },
      { label: "Desktop layout…", run: () => WM.open("settings", "layout") },
    ], { x: e.clientX, y: e.clientY });
  });

  /* ═══ power ═══ */
  function power(kind) {
    closeMenu(); closePop();
    if (kind === "sleep") {
      const s = el(`<div class="screen black" tabindex="0"><div>Sleeping. Click or press a key to wake.</div></div>`);
      document.body.appendChild(s); s.focus();
      const wake = () => s.remove();
      s.addEventListener("click", wake); s.addEventListener("keydown", wake);
    } else if (kind === "restart") {
      WM.closeAll(); renderDock(); boot(1800);
    } else {
      WM.closeAll(); renderDock();
      const s = el(`<div class="screen black"><div><button aria-label="Power on">⏻</button><p>btogsOS is off. Press the button to start it.</p></div></div>`);
      document.body.appendChild(s);
      $("button", s).addEventListener("click", () => { s.remove(); boot(1800, true); });
    }
  }
  function boot(ms, welcome = false) {
    const s = el(`<div class="screen boot"><div><img src="../assets/logo.svg" alt=""><div class="pbar"><i></i></div></div></div>`);
    document.body.appendChild(s);
    let pct = 0; const bar = $("i", s);
    const t = setInterval(() => { pct = Math.min(100, pct + 100 / (ms / 120)); bar.style.width = pct + "%"; }, 120);
    setTimeout(() => { clearInterval(t); s.remove(); if (welcome) WM.open("welcome"); }, ms);
  }

  /* ═══ apps ═══ */
  const APPS = {};

  /* ── Files ── */
  APPS.files = {
    name: "Files", icon: I.files, w: 720, h: 460, keywords: "dolphin folder file manager explorer",
    mount(w, start) {
      const st = { cwd: fs.norm(start || HOME), back: [], fwd: [], sel: null };
      w.body.innerHTML = `<div class="toolbar"><button class="tbtn" data-b title="Back" aria-label="Back">←</button><button class="tbtn" data-f title="Forward" aria-label="Forward">→</button>
        <button class="tbtn" data-u title="Up" aria-label="Up">↑</button><div class="crumbs"></div>
        <button class="tbtn" data-nf title="New folder">＋ Folder</button><button class="tbtn" data-nt title="New text file">＋ File</button></div>
        <div class="split"><nav class="side"></nav><div class="scroll" tabindex="0"><div class="fgrid"></div></div></div><div class="status"></div>`;
      const grid = $(".fgrid", w.body), scroll = $(".scroll", w.body);
      const places = [["Home", HOME, I.home], ["Desktop", HOME + "/Desktop"], ["Documents", HOME + "/Documents"], ["Downloads", HOME + "/Downloads"],
        ["Pictures", HOME + "/Pictures"], ["Music", HOME + "/Music"], ["Videos", HOME + "/Videos"]];
      const go = (p, push = true) => {
        p = fs.norm(p);
        const n = fs.node(p);
        if (!n || n.t !== "d") return notify("Files", `“${fs.pretty(p)}” isn't a folder.`, I.files);
        if (push && p !== st.cwd) { st.back.push(st.cwd); st.fwd = []; }
        st.cwd = p; st.sel = null; render();
      };
      const open = path => {
        const n = fs.node(path);
        if (!n) return;
        if (n.t === "d") return go(path);
        if (fs.isImage(n)) return WM.open("images", path);
        WM.open("editor", path);
      };
      const render = () => {
        if (!fs.node(st.cwd)) st.cwd = HOME;
        w.setTitle(`${fs.base(st.cwd) === "btogsos" && st.cwd === HOME ? "Home" : fs.base(st.cwd)} — Files`);
        $("[data-b]", w.body).disabled = !st.back.length; $("[data-f]", w.body).disabled = !st.fwd.length; $("[data-u]", w.body).disabled = st.cwd === "/";
        const parts = st.cwd.split("/").filter(Boolean);
        $(".crumbs", w.body).innerHTML = `<button data-p="/">${I.disk.replace("<svg", '<svg width="14" height="14"')}</button>` +
          parts.map((p, i) => `<span>›</span><button data-p="/${parts.slice(0, i + 1).join("/")}">${esc(p)}</button>`).join("");
        $$(".crumbs [data-p]", w.body).forEach(b => b.addEventListener("click", () => go(b.dataset.p)));
        $(".side", w.body).innerHTML = "<h5>Places</h5>" + places.map(([n, p, ic]) =>
          `<button class="it ${p === st.cwd ? "sel" : ""}" data-p="${p}">${ic || I.sfolder}${n}</button>`).join("") +
          `<h5>System</h5><button class="it ${st.cwd === "/" ? "sel" : ""}" data-p="/">${I.disk}Root</button>`;
        $$(".side [data-p]", w.body).forEach(b => b.addEventListener("click", () => go(b.dataset.p)));
        let items = [];
        try { items = fs.list(st.cwd); } catch { /* gone */ }
        grid.innerHTML = items.map(({ name, node, path }) => {
          const ic = node.t === "d" ? I.folder : fs.isImage(node) ? `<img src="${esc(node.src)}" alt="">` : I.textfile;
          return `<button class="fi ${st.sel === path ? "sel" : ""}" data-path="${esc(path)}" title="${esc(name)}">${ic}<span>${esc(name)}</span></button>`;
        }).join("") || `<div style="grid-column:1/-1;color:var(--muted);text-align:center;padding:30px">This folder is empty</div>`;
        $(".status", w.body).textContent = `${items.length} item${items.length === 1 ? "" : "s"} · ${fs.pretty(st.cwd)}`;
        $$(".fi", grid).forEach(b => {
          b.addEventListener("click", () => { st.sel = b.dataset.path; $$(".fi", grid).forEach(x => x.classList.toggle("sel", x === b)); });
          b.addEventListener("dblclick", () => open(b.dataset.path));
          b.addEventListener("keydown", e => { if (e.key === "Enter") open(b.dataset.path); });
          b.addEventListener("contextmenu", e => {
            e.preventDefault(); e.stopPropagation(); st.sel = b.dataset.path; b.classList.add("sel");
            const p = b.dataset.path;
            contextMenu([{ label: "Open", run: () => open(p) }, { label: "Rename…", run: () => rename(p) }, "-", { label: "Move to Trash", run: () => del(p) }], { x: e.clientX, y: e.clientY });
          });
        });
      };
      const rename = async p => {
        const n = await ask(w, "Rename to:", fs.base(p), "Rename");
        if (!n || n === fs.base(p)) return;
        try { fs.move(p, fs.parent(p) + "/" + n); } catch (e) { notify("Couldn't rename", e.message, I.files); }
      };
      const del = async p => {
        if (!(await confirmIn(w, `Delete “${fs.base(p)}”?`, "Delete"))) return;
        try { fs.rm(p); } catch (e) { notify("Couldn't delete", e.message, I.files); }
      };
      const create = async (dir) => {
        const n = await ask(w, dir ? "New folder name:" : "New file name:", dir ? "New Folder" : "Untitled.txt", "Create");
        if (!n) return;
        const p = fs.norm(n, st.cwd);
        try { dir ? fs.mkdir(p) : fs.write(p, { text: "" }); st.sel = p; render(); if (!dir) WM.open("editor", p); } catch (e) { notify("Couldn't create", e.message, I.files); }
      };
      $("[data-b]", w.body).addEventListener("click", () => { if (st.back.length) { st.fwd.push(st.cwd); go(st.back.pop(), false); } });
      $("[data-f]", w.body).addEventListener("click", () => { if (st.fwd.length) { st.back.push(st.cwd); go(st.fwd.pop(), false); } });
      $("[data-u]", w.body).addEventListener("click", () => go(fs.parent(st.cwd)));
      $("[data-nf]", w.body).addEventListener("click", () => create(true));
      $("[data-nt]", w.body).addEventListener("click", () => create(false));
      scroll.addEventListener("contextmenu", e => {
        if (e.target.closest(".fi")) return;
        e.preventDefault();
        contextMenu([{ label: "New folder…", run: () => create(true) }, { label: "New text file…", run: () => create(false) }, "-",
          { label: "Open Terminal here", run: () => WM.open("terminal", st.cwd) }], { x: e.clientX, y: e.clientY });
      });
      scroll.addEventListener("keydown", e => { if (e.key === "Delete" && st.sel) del(st.sel); if (e.key === "F2" && st.sel) rename(st.sel); if (e.key === "Backspace" && !e.target.closest("input")) go(fs.parent(st.cwd)); });
      scroll.addEventListener("click", e => { if (!e.target.closest(".fi")) { st.sel = null; $$(".fi", grid).forEach(x => x.classList.remove("sel")); } });
      const onFs = () => render();
      bus.addEventListener("fs", onFs); w.cleanup.push(() => bus.removeEventListener("fs", onFs));
      render();
    },
  };

  /* ── Text Editor ── */
  APPS.editor = {
    name: "Text Editor", icon: I.editor, w: 640, h: 440, keywords: "kate notepad text write",
    mount(w, path) {
      w.state = { path: path || null, dirty: false };
      w.body.innerHTML = `<div class="toolbar"><button class="tbtn" data-new>New</button><button class="tbtn" data-open>Open…</button>
        <button class="tbtn" data-save>Save</button><button class="tbtn" data-saveas>Save as…</button></div>
        <div class="editor"><div class="gutter">1</div><textarea spellcheck="false" aria-label="Text"></textarea></div><div class="status"><span data-pos></span><span data-words></span><span data-file></span></div>`;
      const ta = $("textarea", w.body), gut = $(".gutter", w.body);
      const upd = () => {
        const lines = ta.value.split("\n").length;
        gut.textContent = Array.from({ length: lines }, (_, i) => i + 1).join("\n");
        const before = ta.value.slice(0, ta.selectionStart).split("\n");
        $("[data-pos]", w.body).textContent = `Line ${before.length}, Col ${before[before.length - 1].length + 1}`;
        $("[data-words]", w.body).textContent = `${(ta.value.match(/\S+/g) || []).length} words`;
        $("[data-file]", w.body).textContent = w.state.path ? fs.pretty(w.state.path) : "not saved yet";
        w.setTitle(`${w.state.path ? fs.base(w.state.path) : "Untitled"}${w.state.dirty ? " *" : ""} — Text Editor`);
      };
      const load = p => {
        const n = p && fs.node(p);
        if (p && (!n || n.t !== "f")) { notify("Text Editor", `Can't open “${fs.pretty(p)}”.`, I.editor); return; }
        if (n && fs.isImage(n)) { WM.open("images", p); return; }
        w.state.path = p || null; w.state.dirty = false; ta.value = n ? n.text || "" : ""; upd(); ta.focus();
      };
      const save = async (as) => {
        let p = w.state.path;
        if (as || !p) {
          const n = await ask(w, "Save as:", fs.pretty(p || HOME + "/Documents/Untitled.txt"), "Save");
          if (!n) return false;
          p = fs.norm(n);
        }
        try { fs.write(p, { text: ta.value }); w.state.path = p; w.state.dirty = false; upd(); return true; }
        catch (e) { notify("Couldn't save", e.message, I.editor); return false; }
      };
      ta.addEventListener("input", () => { w.state.dirty = true; upd(); });
      ta.addEventListener("keyup", upd); ta.addEventListener("click", upd);
      ta.addEventListener("scroll", () => { gut.scrollTop = ta.scrollTop; });
      ta.addEventListener("keydown", e => {
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); save(e.shiftKey); }
        if (e.key === "Tab") { e.preventDefault(); const s = ta.selectionStart; ta.setRangeText("    ", s, ta.selectionEnd, "end"); w.state.dirty = true; upd(); }
      });
      $("[data-new]", w.body).addEventListener("click", () => WM.open("editor"));
      $("[data-open]", w.body).addEventListener("click", async () => { const n = await ask(w, "Open file:", "~/Documents/", "Open"); if (n) load(fs.norm(n)); });
      $("[data-save]", w.body).addEventListener("click", () => save(false));
      $("[data-saveas]", w.body).addEventListener("click", () => save(true));
      w.save = save;
      load(path);
    },
    async beforeClose(w) {
      if (!w.state.dirty) return true;
      WM.restore(w);
      return confirmIn(w, `Close “${w.state.path ? fs.base(w.state.path) : "Untitled"}” without saving?`, "Close without saving");
    },
  };

  /* ── Terminal ── */
  APPS.terminal = {
    name: "Terminal", icon: I.terminal, w: 640, h: 400, keywords: "konsole shell bash command line",
    mount(w, startDir) {
      const st = { cwd: startDir && fs.node(startDir) ? startDir : HOME, hist: store.get("history", []), hi: -1 };
      w.body.innerHTML = `<div class="term" tabindex="-1"></div>`;
      const term = $(".term", w.body);
      const out = (html, cls = "") => { term.insertBefore(el(`<div class="${cls}">${html}</div>`), lineEl); };
      const text = (s, cls) => out(esc(s), cls);
      const prompt = () => `<span class="t-p">btogsos@btogsos</span>:<span class="t-c">${esc(fs.pretty(st.cwd))}</span>$ `;
      const lineEl = el(`<div class="line"><span class="ps"></span><input aria-label="Command" spellcheck="false" autocomplete="off"></div>`);
      term.appendChild(lineEl);
      const input = $("input", lineEl);
      const setPrompt = () => { $(".ps", lineEl).innerHTML = prompt(); w.setTitle(`${fs.pretty(st.cwd)} : bash — Terminal`); };
      term.addEventListener("click", () => { if (!getSelection().toString()) input.focus(); });
      w.el.addEventListener("pointerup", () => { if (WM.focused === w && !getSelection().toString()) setTimeout(() => input.focus({ preventScroll: true }), 0); });
      const p = a => fs.norm(a, st.cwd);
      const cmds = {
        help: () => text(`btogsOS web terminal. Commands:
  ls [-a] [dir]     cd [dir]        pwd           cat FILE        echo TEXT [> FILE]
  mkdir DIR         touch FILE      rm [-r] PATH  mv FROM TO      clear
  open APP|FILE     date            uname [-a]    whoami          hostname
  neofetch          free -h         uptime        history         exit
  btosctl preset btogsos|windows|macos|ubuntu    btosctl menu compact|grid|list
  btosctl mode dark|light   btosctl buttons left|right   btosctl effects on|off
  btosctl show      sudo apt install paint|mines   Ctrl+L clears, Tab completes`),
        ls: args => {
          const all = args.includes("-a"), target = args.filter(a => !a.startsWith("-"))[0];
          const dir = target ? p(target) : st.cwd, n = fs.node(dir);
          if (!n) throw new Error(`ls: cannot access '${target}': No such file or directory`);
          if (n.t === "f") return text(fs.base(dir));
          const items = fs.list(dir).filter(i => all || !i.name.startsWith("."));
          out(items.map(i => i.node.t === "d" ? `<span class="t-c t-b">${esc(i.name)}/</span>` : fs.isImage(i.node) ? `<span class="t-p">${esc(i.name)}</span>` : esc(i.name)).join("   ") || "");
        },
        cd: args => {
          const t = args[0] ? p(args[0]) : HOME, n = fs.node(t);
          if (!n) throw new Error(`cd: ${args[0]}: No such file or directory`);
          if (n.t !== "d") throw new Error(`cd: ${args[0]}: Not a directory`);
          st.cwd = t;
        },
        pwd: () => text(st.cwd),
        cat: args => {
          if (!args.length) throw new Error("cat: missing file name");
          args.forEach(a => {
            const n = fs.node(p(a));
            if (!n) throw new Error(`cat: ${a}: No such file or directory`);
            if (n.t === "d") throw new Error(`cat: ${a}: Is a directory`);
            text(fs.isImage(n) ? `(${a} is an image; try: open ${a})` : (n.text || "").replace(/\n$/, ""));
          });
        },
        echo: (args, raw) => {
          const m = raw.match(/^echo\s+(.*?)\s*(>>?)\s*(\S+)\s*$/);
          const strip = s => s.replace(/^(["'])(.*)\1$/, "$2");
          if (m) { fs.write(p(m[3]), { text: strip(m[1]) + "\n" }, m[2] === ">>"); return; }
          text(strip(raw.replace(/^echo\s?/, "")));
        },
        mkdir: args => { if (!args.length) throw new Error("mkdir: missing operand"); args.filter(a => a !== "-p").forEach(a => fs.mkdir(p(a))); },
        touch: args => { if (!args.length) throw new Error("touch: missing file operand"); args.forEach(a => { if (!fs.node(p(a))) fs.write(p(a), { text: "" }); }); },
        rm: args => {
          const rec = args.some(a => /^-[a-z]*r/.test(a));
          const targets = args.filter(a => !a.startsWith("-"));
          if (!targets.length) throw new Error("rm: missing operand");
          targets.forEach(a => {
            const t = p(a), n = fs.node(t);
            if (!n) throw new Error(`rm: cannot remove '${a}': No such file or directory`);
            if (n.t === "d" && !rec) throw new Error(`rm: cannot remove '${a}': Is a directory`);
            if (t === "/" || t === HOME) throw new Error(`rm: refusing to remove '${a}'`);
            fs.rm(t);
          });
        },
        mv: args => { if (args.length !== 2) throw new Error("mv: usage: mv FROM TO"); fs.move(p(args[0]), p(args[1])); },
        clear: () => { $$(":scope > div:not(.line)", term).forEach(x => x.remove()); },
        date: () => text(new Date().toString()),
        uname: args => text(args.includes("-a") ? `Linux btogsos 6.12.0-btogsos-amd64 #1 SMP PREEMPT_DYNAMIC Debian 6.12 x86_64 GNU/Linux` : "Linux"),
        whoami: () => text("btogsos"),
        hostname: () => text("btogsos"),
        uptime: () => { const m = Math.floor(performance.now() / 60000); text(` ${new Date().toLocaleTimeString()} up ${m} min,  1 user,  load average: 0.12, 0.08, 0.05`); },
        free: () => text(`               total        used        free      shared  buff/cache   available
Mem:           3.7Gi       1.1Gi       1.6Gi        91Mi       1.0Gi       2.4Gi
Swap:          1.8Gi          0B       1.8Gi`),
        history: () => text(st.hist.slice(-30).map((h, i) => `${String(i + 1).padStart(5)}  ${h}`).join("\n")),
        exit: () => WM.close(w),
        neofetch: () => out(`<span class="t-p">   ▄▄▄▄▄▄▄▄▄▄<span class="t-c">▄</span>
   █████████<span class="t-c">██▄</span>     </span><span class="t-b">btogsos</span>@<span class="t-b">btogsos</span>
<span class="t-p">   ██ ▀▄ ██████     </span>-----------------
<span class="t-p">   ██  ▄▀ █████     </span><span class="t-p">OS</span>: btogsOS ${VERSION} (Debian 13 based)
<span class="t-p">   ██ ▀  ▄▄▄ ██     </span><span class="t-p">Kernel</span>: 6.12.0-btogsos-amd64
<span class="t-p">   ████████████     </span><span class="t-p">DE</span>: KDE Plasma 6 (web edition)
<span class="t-p">    ▀▀▀▀▀▀▀▀▀▀      </span><span class="t-p">Layout</span>: ${esc(PRESETS[S.preset].name)}, ${esc(S.mode)} mode
                    <span class="t-p">Shell</span>: bash (in your browser)
                    <span class="t-p">Windows</span>: ${WM.wins.length} open`),
        btosctl: args => {
          const [what, val] = args;
          const opts = { preset: Object.keys(PRESETS), menu: ["compact", "grid", "list"], mode: ["dark", "light"], buttons: ["left", "right"], effects: ["on", "off"] };
          if (what === "show" || !what) return text(`preset=${S.preset}\nmenu=${S.menu}\nmode=${S.mode}\nbuttons=${S.buttons}\neffects=${S.effects ? "on" : "off"}\nwallpaper=${S.wallpaper}`);
          if (what === "doctor") return out(`<span class="t-g">✔</span> dock layout ok\n<span class="t-g">✔</span> theme ok\n<span class="t-g">✔</span> start menu ok`);
          if (!opts[what]) throw new Error(`btosctl: unknown setting '${what}' (try: btosctl show)`);
          if (!opts[what].includes(val)) throw new Error(`btosctl ${what}: choose one of: ${opts[what].join(", ")}`);
          if (what === "preset") { set("menu", PRESETS[val].menu); set("preset", val); }
          else if (what === "effects") set("effects", val === "on");
          else set(what, val);
          out(`<span class="t-g">Applied:</span> ${esc(what)} = ${esc(val)}`);
        },
        apt: args => {
          if (args[0] !== "install") throw new Error("apt: this web version only knows: sudo apt install paint|mines");
          if (!args[1]) throw new Error("apt install: which package?");
          const id = args[1];
          if (!APPS[id] || !APPS[id].installable) throw new Error(`E: Unable to locate package ${id}`);
          if (S.installed.includes(id)) return text(`${id} is already the newest version.`);
          text(`Reading package lists... Done\nSetting up ${id} ...`);
          installApp(id);
        },
        sudo: (args, raw) => run(raw.replace(/^sudo\s+/, "")),
        open: args => {
          if (!args[0]) throw new Error("open: what? (an app name like files, or a file)");
          if (APPS[args[0]]) return WM.open(args[0]);
          const t = p(args[0]), n = fs.node(t);
          if (!n) throw new Error(`open: ${args[0]}: not an app or a file`);
          if (n.t === "d") WM.open("files", t); else if (fs.isImage(n)) WM.open("images", t); else WM.open("editor", t);
        },
      };
      const run = line => {
        const raw = line.trim();
        if (!raw) return;
        const [cmd, ...args] = raw.split(/\s+/);
        const f = cmds[cmd];
        if (!f) return text(`${cmd}: command not found (type help)`, "t-r");
        try { f(args, raw); } catch (e) { text(e.message, "t-r"); }
      };
      input.addEventListener("keydown", e => {
        if (e.key === "Enter") {
          const v = input.value; input.value = "";
          out(prompt() + esc(v));
          if (v.trim()) { st.hist.push(v); st.hist = st.hist.slice(-200); store.set("history", st.hist); }
          st.hi = -1;
          run(v); setPrompt(); term.scrollTop = term.scrollHeight;
        } else if (e.key === "ArrowUp") {
          e.preventDefault(); if (!st.hist.length) return;
          st.hi = st.hi < 0 ? st.hist.length - 1 : Math.max(0, st.hi - 1); input.value = st.hist[st.hi];
        } else if (e.key === "ArrowDown") {
          e.preventDefault(); if (st.hi < 0) return;
          st.hi++; if (st.hi >= st.hist.length) { st.hi = -1; input.value = ""; } else input.value = st.hist[st.hi];
        } else if (e.key === "Tab") {
          e.preventDefault();
          const parts = input.value.split(" "), last = parts[parts.length - 1];
          let cands;
          if (parts.length === 1) cands = Object.keys(cmds).filter(c => c.startsWith(last));
          else {
            const dir = last.includes("/") ? last.slice(0, last.lastIndexOf("/") + 1) : "";
            try { cands = fs.list(p(dir || ".")).map(i => dir + i.name + (i.node.t === "d" ? "/" : "")).filter(n => n.startsWith(last)); } catch { cands = []; }
          }
          if (cands.length === 1) { parts[parts.length - 1] = cands[0] + (parts.length === 1 ? " " : ""); input.value = parts.join(" "); }
          else if (cands.length > 1) { out(prompt() + esc(input.value)); text(cands.join("   ")); term.scrollTop = term.scrollHeight; }
        } else if (e.ctrlKey && e.key.toLowerCase() === "l") { e.preventDefault(); cmds.clear(); }
        else if (e.ctrlKey && e.key.toLowerCase() === "c") { if (!getSelection().toString()) { out(prompt() + esc(input.value) + "^C"); input.value = ""; } }
      });
      text(`btogsOS ${VERSION} web terminal. Type help to see what works.`, "t-m");
      setPrompt();
      setTimeout(() => input.focus(), 50);
    },
  };

  /* ── Web Browser ── */
  const PAGES = {
    "btos://about": () => `<div class="page"><h1>btogsOS</h1><p>A Debian system, cut to fit: Debian 13 underneath, a trimmed and quiet KDE Plasma 6 on top, and one dock you can shape into whatever you're used to.</p>
      <h2>Get it</h2><p>The real thing is a live USB image: <button class="linkish" data-ext="https://github.com/btogs100/btogsos/releases/latest">download the ISO ↗</button> or <button class="linkish" data-ext="https://github.com/btogs100/btogsos">see the source ↗</button>.</p>
      <h2>This web version</h2><p>Runs entirely in your browser. Files, settings and installed apps are kept in this browser's storage only. Reset it any time in Settings → About.</p></div>`,
    "btos://help": () => `<div class="page"><h1>Help</h1><h2>Keyboard</h2><p>Alt+F1 opens the applications menu. Ctrl+Alt+T opens a terminal. Escape closes menus. In the editor, Ctrl+S saves.</p>
      <h2>Windows</h2><p>Drag a title bar to move; drag it to the top edge or double-click it to maximise; drag the bottom-right corner to resize. Right-click a dock icon for more.</p>
      <h2>Terminal</h2><p>Type <code>help</code>. <code>btosctl preset macos</code> changes the whole layout, just like on the real system.</p></div>`,
  };
  APPS.browser = {
    name: "Web Browser", icon: I.browser, w: 820, h: 540, keywords: "firefox internet web",
    mount(w, url) {
      const st = { back: [], fwd: [], url: null };
      w.body.innerHTML = `<div class="toolbar"><button class="tbtn" data-b aria-label="Back">←</button><button class="tbtn" data-f aria-label="Forward">→</button>
        <button class="tbtn" data-r aria-label="Reload">↻</button><button class="tbtn" data-h aria-label="Home">⌂</button>
        <form style="display:flex;flex:1"><input class="field" aria-label="Address" spellcheck="false" autocomplete="off"></form>
        <button class="tbtn" data-x title="Open this page in a real browser tab">↗</button></div><div class="bview"></div>`;
      const view = $(".bview", w.body), addr = $("input", w.body);
      const fix = u => {
        u = u.trim();
        if (/^btos:\/\//.test(u)) return u;
        if (/^https?:\/\//i.test(u)) return u;
        if (/^[\w-]+(\.[\w-]+)+(\/.*)?$/.test(u)) return "https://" + u;
        return "btos://search?q=" + encodeURIComponent(u);
      };
      const show = (u, push = true) => {
        if (push && st.url) { st.back.push(st.url); st.fwd = []; }
        st.url = u; addr.value = u === "btos://start" ? "" : u;
        $("[data-b]", w.body).disabled = !st.back.length; $("[data-f]", w.body).disabled = !st.fwd.length;
        if (u === "btos://start") {
          view.innerHTML = `<div class="startpage"><div><div class="t" data-time></div><form><input placeholder="Search or type an address" aria-label="Search"></form>
            <div class="quick"><button data-go="btos://about">About btogsOS</button><button data-go="btos://help">Help</button>
            <button data-go="https://en.wikipedia.org/wiki/Debian">Debian on Wikipedia</button><button data-go="https://kde.org">KDE</button></div></div></div>`;
          const t = $("[data-time]", view); const upd = () => { t.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); }; upd();
          $("form", view).addEventListener("submit", e => { e.preventDefault(); const v = $("input", view).value; if (v.trim()) show(fix(v)); });
          setTimeout(() => $("input", view)?.focus(), 30);
          w.setTitle("New Tab — Web Browser");
        } else if (u.startsWith("btos://search")) {
          const q = decodeURIComponent(u.split("q=")[1] || "");
          const hits = Object.keys(PAGES).filter(k => PAGES[k]().toLowerCase().includes(q.toLowerCase()));
          view.innerHTML = `<div class="page"><h1>Results for “${esc(q)}”</h1>${hits.map(h => `<p><button class="linkish" data-go="${h}">${h}</button></p>`).join("") || "<p>Nothing in this web version matches.</p>"}
            <p><button class="linkish" data-ext="https://duckduckgo.com/?q=${encodeURIComponent(q)}">Search the web for “${esc(q)}” in a real tab ↗</button></p></div>`;
          w.setTitle(`${q} — Search`);
        } else if (PAGES[u]) {
          view.innerHTML = PAGES[u](); w.setTitle(`${u.replace("btos://", "")} — Web Browser`);
        } else {
          view.innerHTML = `<div class="note">Many websites refuse to be shown inside another page. If this stays blank, use ↗ to open it in a real browser tab.</div>
            <iframe src="${esc(u)}" sandbox="allow-scripts allow-same-origin allow-forms allow-popups" referrerpolicy="no-referrer" title="Web page"></iframe>`;
          view.style.display = "flex"; view.style.flexDirection = "column"; $("iframe", view).style.flex = "1";
          w.setTitle(`${u.replace(/^https?:\/\//, "")} — Web Browser`);
          return;
        }
        view.style.display = ""; view.style.flexDirection = "";
      };
      view.addEventListener("click", e => {
        const g = e.target.closest("[data-go]"); if (g) return show(g.dataset.go);
        const x = e.target.closest("[data-ext]"); if (x) window.open(x.dataset.ext, "_blank", "noopener");
      });
      $("form", w.body).addEventListener("submit", e => { e.preventDefault(); if (addr.value.trim()) show(fix(addr.value)); });
      $("[data-b]", w.body).addEventListener("click", () => { if (st.back.length) { st.fwd.push(st.url); show(st.back.pop(), false); } });
      $("[data-f]", w.body).addEventListener("click", () => { if (st.fwd.length) { st.back.push(st.url); show(st.fwd.pop(), false); } });
      $("[data-r]", w.body).addEventListener("click", () => show(st.url, false));
      $("[data-h]", w.body).addEventListener("click", () => show("btos://start"));
      $("[data-x]", w.body).addEventListener("click", () => {
        const u = st.url && /^https?:/.test(st.url) ? st.url : "https://github.com/btogs100/btogsos";
        window.open(u, "_blank", "noopener");
      });
      show(url ? fix(url) : "btos://start", false);
    },
  };

  /* ── BtOS Settings ── */
  APPS.settings = {
    name: "BtOS Settings", icon: I.settings, w: 760, h: 520, single: true, keywords: "preferences control panel dock layout theme wallpaper",
    mount(w, section) {
      w.state = { sec: section || "layout" };
      const secs = [["layout", "Layout"], ["menu", "Start menu"], ["appearance", "Appearance"], ["software", "Software"], ["about", "About"]];
      w.body.innerHTML = `<div class="split"><nav class="side"></nav><div class="set-main"></div></div>`;
      const main = $(".set-main", w.body);
      const mini = id => {
        const p = PRESETS[id];
        const dock = p.dock === "fill-left" ? "left:0;top:0;bottom:0;width:10px" : p.dock === "fill-bottom" ? "left:0;right:0;bottom:0;height:8px" : "left:30%;right:30%;bottom:5px;height:8px";
        return `<div class="mini"><i style="${dock};border-radius:${p.radius ? 3 : 0}px"></i>${p.tray === "floating" ? '<i style="right:4px;top:4px;width:22px;height:6px"></i>' : ""}</div>`;
      };
      const seg = (key, opts) => `<span class="seg" data-seg="${key}">${opts.map(([v, l]) => `<button data-v="${v}" class="${String(S[key]) === String(v) ? "on" : ""}">${l}</button>`).join("")}</span>`;
      const render = () => {
        $(".side", w.body).innerHTML = secs.map(([k, l]) => `<button class="it ${k === w.state.sec ? "sel" : ""}" data-s="${k}">${l}</button>`).join("");
        $$(".side [data-s]", w.body).forEach(b => b.addEventListener("click", () => { w.state.sec = b.dataset.s; render(); }));
        const s = w.state.sec;
        if (s === "layout") {
          main.innerHTML = `<h3>Layout</h3><p class="d">Layout and behaviour only: your apps stay pinned.</p>
            <div class="cards">${Object.keys(PRESETS).map(id => `<button class="card ${S.preset === id ? "on" : ""}" data-preset="${id}">${mini(id)}<b>${PRESETS[id].name}</b><small>${PRESETS[id].desc}</small></button>`).join("")}</div>
            <div class="srow"><span>Window buttons<small>Where minimise, maximise and close sit</small></span>${seg("buttons", [["left", "Left"], ["right", "Right"]])}</div>`;
        } else if (s === "menu") {
          main.innerHTML = `<h3>Start menu</h3><p class="d">How the applications menu opens.</p>
            <div class="cards">${[["compact", "Compact", "Pinned apps + list, next to the button"], ["grid", "Fullscreen grid", "Every app, big icons"], ["list", "Classic list", "One column"]]
              .map(([v, n, d]) => `<button class="card ${S.menu === v ? "on" : ""}" data-menu="${v}"><b>${n}</b><small>${d}</small></button>`).join("")}</div>
            <div class="srow"><span>Try it<small>Opens the menu as it is now</small></span><button class="tbtn primary" data-try>Open menu</button></div>`;
        } else if (s === "appearance") {
          main.innerHTML = `<h3>Appearance</h3>
            <div class="srow"><span>Mode</span>${seg("mode", [["dark", "Dark"], ["light", "Light"]])}</div>
            <div class="srow"><span>Blur and translucency<small>Off is faster on weak graphics</small></span><button class="switch ${S.effects ? "on" : ""}" data-fx aria-label="Effects"></button></div>
            <h3 style="margin-top:8px">Wallpaper</h3><div class="cards">${Object.keys(WALLS).map(k => `<button class="card ${S.wallpaper === k ? "on" : ""}" data-wall="${k}"><div class="wall-pick" style="background:${WALLS[k][S.mode]};background-size:cover"></div><b>${WALLS[k].name}</b></button>`).join("")}</div>`;
        } else if (s === "software") {
          main.innerHTML = `<h3>Software</h3><p class="d">Apps come from Discover. On the real btogsOS, Debian's packages and Flathub.</p>
            <div class="srow"><span>Discover<small>${S.installed.length} extra app${S.installed.length === 1 ? "" : "s"} installed</small></span><button class="tbtn primary" data-disc>Open Discover</button></div>`;
        } else {
          main.innerHTML = `<h3>About</h3>
            <div class="srow"><span>btogsOS</span><span>${VERSION} (web edition)</span></div>
            <div class="srow"><span>Based on</span><span>Debian 13 · KDE Plasma 6</span></div>
            <div class="srow"><span>This web version<small>Files, settings and apps are kept in this browser only</small></span><button class="tbtn" data-reset>Reset everything…</button></div>
            <div class="srow"><span>The real thing<small>A live USB image you can try or install</small></span><button class="tbtn primary" data-get>Get btogsOS ↗</button></div>`;
        }
        $$("[data-preset]", main).forEach(b => b.addEventListener("click", () => { S.menu = PRESETS[b.dataset.preset].menu; set("preset", b.dataset.preset); }));
        $$("[data-menu]", main).forEach(b => b.addEventListener("click", () => set("menu", b.dataset.menu)));
        $$("[data-seg]", main).forEach(g => $$("button", g).forEach(b => b.addEventListener("click", () => set(g.dataset.seg, b.dataset.v))));
        $$("[data-wall]", main).forEach(b => b.addEventListener("click", () => set("wallpaper", b.dataset.wall)));
        $("[data-fx]", main)?.addEventListener("click", () => set("effects", !S.effects));
        $("[data-try]", main)?.addEventListener("click", () => setTimeout(openMenu, 50));
        $("[data-disc]", main)?.addEventListener("click", () => WM.open("store"));
        $("[data-get]", main)?.addEventListener("click", () => window.open("https://btogs100.github.io/btogsos/#download", "_blank", "noopener"));
        $("[data-reset]", main)?.addEventListener("click", async () => {
          if (!(await confirmIn(w, "Reset files, settings and apps of this web desktop?", "Reset"))) return;
          store.clear(); location.reload();
        });
      };
      w.render = render;
      const onS = () => render();
      bus.addEventListener("settings", onS); w.cleanup.push(() => bus.removeEventListener("settings", onS));
      render();
    },
    onArg(w, section) { if (section) { w.state.sec = section; w.render(); } },
  };

  /* ── Discover ── */
  function installApp(id, done) {
    if (S.installed.includes(id)) return;
    S.installed = S.installed.concat(id); store.set("settings", S);
    notify("Installed", `${APPS[id].name} is ready in the applications menu.`, APPS[id].icon);
    emit("apps"); if (done) done();
  }
  APPS.store = {
    name: "Discover", icon: I.store, w: 640, h: 480, single: true, keywords: "software store install apps",
    mount(w) {
      w.body.innerHTML = `<div class="scroll" style="padding-top:12px"></div>`;
      const box = $(".scroll", w.body);
      const render = () => {
        const extra = Object.keys(APPS).filter(id => APPS[id].installable);
        const core = ["files", "browser", "terminal", "editor", "calc", "images", "docs", "monitor"];
        box.innerHTML = `<div class="sect" style="padding:0 14px 8px;color:var(--muted);font-weight:600">Available</div>` +
          extra.map(id => {
            const has = S.installed.includes(id);
            return `<div class="app-row">${APPS[id].icon}<div class="grow"><b>${APPS[id].name}</b><span>${APPS[id].desc}</span><div class="bar" hidden><i></i></div></div>
              ${has ? `<button class="tbtn" data-rm="${id}">Remove</button><button class="tbtn primary" data-open="${id}">Open</button>` : `<button class="tbtn primary" data-inst="${id}">Install</button>`}</div>`;
          }).join("") +
          `<div class="sect" style="padding:8px 14px;color:var(--muted);font-weight:600">Installed with btogsOS</div>` +
          core.map(id => `<div class="app-row">${APPS[id].icon}<div class="grow"><b>${APPS[id].name}</b><span>${APPS[id].desc || "Part of btogsOS"}</span></div><button class="tbtn" data-open="${id}">Open</button></div>`).join("");
        $$("[data-open]", box).forEach(b => b.addEventListener("click", () => WM.open(b.dataset.open)));
        $$("[data-rm]", box).forEach(b => b.addEventListener("click", () => {
          const id = b.dataset.rm; WM.of(id).forEach(x => WM.close(x));
          S.installed = S.installed.filter(x => x !== id); store.set("settings", S); emit("apps");
        }));
        $$("[data-inst]", box).forEach(b => b.addEventListener("click", () => {
          b.disabled = true; b.textContent = "Installing…";
          const bar = $(".bar", b.closest(".app-row")); bar.hidden = false; let pct = 0;
          const t = setInterval(() => { pct += 12 + Math.random() * 14; $("i", bar).style.width = Math.min(100, pct) + "%"; if (pct >= 100) { clearInterval(t); installApp(b.dataset.inst); } }, 160);
          w.timers.push(t);
        }));
      };
      const onA = () => render();
      bus.addEventListener("apps", onA); w.cleanup.push(() => bus.removeEventListener("apps", onA));
      render();
    },
  };

  /* ── Calculator ── */
  APPS.calc = {
    name: "Calculator", icon: I.calc, w: 300, h: 420, desc: "Everyday sums", keywords: "kcalc math",
    mount(w) {
      let expr = "", last = "";
      const keys = ["C", "(", ")", "÷", "7", "8", "9", "×", "4", "5", "6", "−", "1", "2", "3", "+", "0", ".", "⌫", "="];
      w.body.innerHTML = `<div class="calc" tabindex="0"><div class="disp"><small></small><div>0</div></div><div class="keys">${keys.map(k =>
        `<button class="${"÷×−+()".includes(k) ? "op" : ""} ${k === "=" ? "eq" : ""}" data-k="${k}">${k}</button>`).join("")}</div></div>`;
      const disp = $(".disp div", w.body), hist = $(".disp small", w.body);
      const show = () => { disp.textContent = expr || "0"; hist.textContent = last; };
      const evaluate = () => {
        const js = expr.replace(/×/g, "*").replace(/÷/g, "/").replace(/−/g, "-");
        if (!/^[\d+\-*/().\s]+$/.test(js)) return;
        try {
          const v = Function(`"use strict"; return (${js})`)();
          if (!isFinite(v)) throw new Error();
          last = expr + " ="; expr = String(Math.round(v * 1e12) / 1e12);
        } catch { last = "Error"; }
        show();
      };
      const press = k => {
        if (k === "C") { expr = ""; last = ""; } else if (k === "⌫") expr = expr.slice(0, -1);
        else if (k === "=") return evaluate();
        else expr += k;
        show();
      };
      $$("[data-k]", w.body).forEach(b => b.addEventListener("click", () => press(b.dataset.k)));
      const map = { "*": "×", "/": "÷", "-": "−", "+": "+", Enter: "=", "=": "=", Backspace: "⌫", Escape: "C", Delete: "C" };
      w.el.addEventListener("keydown", e => {
        if (/^[\d.()]$/.test(e.key)) press(e.key); else if (map[e.key]) { e.preventDefault(); e.stopPropagation(); press(map[e.key]); }
      });
      setTimeout(() => $(".calc", w.body).focus(), 30);
    },
  };

  /* ── System Monitor ── */
  APPS.monitor = {
    name: "System Monitor", icon: I.monitor, w: 620, h: 480, desc: "See what's running", keywords: "task manager processes cpu memory",
    mount(w) {
      w.body.innerHTML = `<div class="mon"><div class="charts"><div class="chart"><b>CPU</b> <span data-cpu></span><canvas width="300" height="80"></canvas></div>
        <div class="chart"><b>Memory</b> <span data-mem></span><canvas width="300" height="80"></canvas></div></div>
        <div style="color:var(--muted)">Processes: open windows can be ended here.</div><div class="ptable"><table><thead><tr><th>Name</th><th>CPU</th><th>Memory</th><th></th></tr></thead><tbody></tbody></table></div></div>`;
      const [cc, mc] = $$("canvas", w.body);
      const cpu = Array(60).fill(5), mem = Array(60).fill(28);
      const color = () => getComputedStyle(document.body).getPropertyValue("--focus").trim(), accent = () => getComputedStyle(document.body).getPropertyValue("--accent").trim();
      const draw = (c, data, col) => {
        const x = c.getContext("2d"), W = c.width, H = c.height;
        x.clearRect(0, 0, W, H); x.beginPath(); x.moveTo(0, H);
        data.forEach((v, i) => x.lineTo(i * W / (data.length - 1), H - v / 100 * H));
        x.lineTo(W, H); x.closePath(); x.globalAlpha = .25; x.fillStyle = col; x.fill();
        x.globalAlpha = 1; x.beginPath(); data.forEach((v, i) => x[i ? "lineTo" : "moveTo"](i * W / (data.length - 1), H - v / 100 * H)); x.strokeStyle = col; x.lineWidth = 2; x.stroke();
      };
      const sys = [["systemd", 0.1, 12], ["kwin_wayland", 2.1, 148], ["plasmashell", 1.4, 286], ["pipewire", 0.3, 18], ["NetworkManager", 0.1, 21]];
      const step = () => {
        const busy = WM.wins.length * 3 + Math.random() * 12;
        cpu.push(Math.min(100, busy)); cpu.shift();
        mem.push(Math.min(95, 26 + WM.wins.length * 4 + Math.random() * 2)); mem.shift();
        draw(cc, cpu, color()); draw(mc, mem, accent());
        $("[data-cpu]", w.body).textContent = cpu[cpu.length - 1].toFixed(0) + "%";
        $("[data-mem]", w.body).textContent = (mem[mem.length - 1] * 0.037).toFixed(1) + " of 3.7 GiB";
        $("tbody", w.body).innerHTML = WM.wins.map(x => `<tr><td>${esc(APPS[x.app].name)}</td><td>${(Math.random() * 3).toFixed(1)}%</td><td>${40 + (x.id * 37) % 160} MB</td><td><button class="tbtn" data-end="${x.id}">End</button></td></tr>`).join("") +
          sys.map(([n, c, m]) => `<tr><td>${n}</td><td>${(c + Math.random() * .4).toFixed(1)}%</td><td>${m} MB</td><td></td></tr>`).join("");
        $$("[data-end]", w.body).forEach(b => b.addEventListener("click", () => { const t = WM.wins.find(x => x.id === +b.dataset.end); if (t) { t.state && (t.state.dirty = false); WM.close(t); } }));
      };
      step(); w.every(1000, step);
    },
  };

  /* ── Image Viewer ── */
  APPS.images = {
    name: "Image Viewer", icon: I.images, w: 700, h: 500, desc: "Look at pictures", keywords: "gwenview photos pictures",
    mount(w, path) {
      w.body.innerHTML = `<div class="toolbar"><button class="tbtn" data-p aria-label="Previous">← Previous</button><button class="tbtn" data-n aria-label="Next">Next →</button>
        <span style="flex:1"></span><button class="tbtn" data-wall>Set as wallpaper</button></div><div class="viewer" tabindex="0"><img alt=""></div><div class="status"></div>`;
      let list = [], i = 0;
      const load = p => {
        const dir = p ? fs.parent(p) : HOME + "/Pictures";
        try { list = fs.list(dir).filter(x => fs.isImage(x.node)); } catch { list = []; }
        i = Math.max(0, list.findIndex(x => x.path === p));
        show();
      };
      const show = () => {
        const it = list[i];
        $("img", w.body).src = it ? it.node.src : "";
        $(".status", w.body).textContent = it ? `${i + 1} of ${list.length} · ${fs.pretty(it.path)}` : "No pictures here";
        w.setTitle(`${it ? it.name : "No picture"} — Image Viewer`);
      };
      $("[data-p]", w.body).addEventListener("click", () => { if (list.length) { i = (i - 1 + list.length) % list.length; show(); } });
      $("[data-n]", w.body).addEventListener("click", () => { if (list.length) { i = (i + 1) % list.length; show(); } });
      $(".viewer", w.body).addEventListener("keydown", e => { if (e.key === "ArrowLeft") $("[data-p]", w.body).click(); if (e.key === "ArrowRight") $("[data-n]", w.body).click(); });
      $("[data-wall]", w.body).addEventListener("click", () => {
        const it = list[i]; if (!it) return;
        WALLS.custom = { name: "Your picture", dark: `url('${it.node.src}')`, light: `url('${it.node.src}')` };
        store.set("customWall", it.node.src); set("wallpaper", "custom");
        notify("Wallpaper", `${it.name} is now the wallpaper.`, I.images);
      });
      w.load = load; load(path);
    },
    onArg(w, path) { w.load(path); },
  };

  /* ── Documents ── */
  APPS.docs = {
    name: "Documents", icon: I.docs, w: 620, h: 560, desc: "Read documents", keywords: "okular pdf reader",
    mount(w) {
      w.body.innerHTML = `<div class="toolbar"><button class="tbtn" data-zo>−</button><span data-z>100%</span><button class="tbtn" data-zi>＋</button></div>
        <div class="scroll" style="background:var(--side);padding:20px"><div data-page style="background:#fff;color:#2B2D31;max-width:520px;margin:0 auto;padding:36px 40px;box-shadow:0 4px 18px rgba(0,0,0,.25);transform-origin:top center;user-select:text">
        <h2 style="margin-top:0;color:#1E1F22">btogsOS release notes</h2>
        <p><b>0.1.9</b>: faster start on slow PCs (zstd), an on-screen report instead of a frozen loading screen, source zip in every release.</p>
        <p><b>0.1.8</b>: firmware for AMD and NVIDIA graphics and many more Wi-Fi chips; the btogsOS boot menu on every stick; built and tested automatically.</p>
        <p><b>0.1.7</b>: boots in VirtualBox, on BIOS and UEFI, as DVD and USB.</p>
        <p><b>0.1.5–0.1.6</b>: themed boot menu, Secure Boot fixes.</p>
        <p><b>0.1.0–0.1.4</b>: the first versions: dock presets, BtOS Settings, welcome wizard, installer, opt-in NVIDIA driver.</p></div></div>`;
      let z = 1; const pg = $("[data-page]", w.body);
      const zoom = d => { z = Math.min(2, Math.max(.5, z + d)); pg.style.transform = `scale(${z})`; $("[data-z]", w.body).textContent = Math.round(z * 100) + "%"; };
      $("[data-zo]", w.body).addEventListener("click", () => zoom(-.1)); $("[data-zi]", w.body).addEventListener("click", () => zoom(.1));
      w.setTitle("release-notes.pdf — Documents");
    },
  };

  /* ── Paint (installable) ── */
  APPS.paint = {
    name: "Paint", icon: I.paint, w: 760, h: 560, installable: true, desc: "Draw with a brush and colours, save to Pictures", keywords: "draw sketch",
    mount(w) {
      const cols = ["#1E1F22", "#FF7A1A", "#2EC4D6", "#E5534B", "#4FB878", "#3B82C4", "#FFD27A", "#7E5BD6", "#FFFFFF"];
      w.body.innerHTML = `<div class="toolbar">${cols.map((c, i) => `<button class="sw ${i === 1 ? "on" : ""}" data-c="${c}" style="background:${c}" aria-label="Colour ${c}"></button>`).join("")}
        <label style="display:flex;align-items:center;gap:6px;margin-left:8px">Size <input type="range" min="1" max="40" value="6"></label>
        <span style="flex:1"></span><button class="tbtn" data-clear>Clear</button><button class="tbtn primary" data-save>Save to Pictures</button></div>
        <div class="paint"><canvas width="680" height="420"></canvas></div>`;
      const c = $("canvas", w.body), x = c.getContext("2d");
      x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.lineCap = x.lineJoin = "round";
      let col = cols[1], size = 6, drawing = false, lastP = null;
      const pos = e => { const r = c.getBoundingClientRect(); return { x: (e.clientX - r.left) * c.width / r.width, y: (e.clientY - r.top) * c.height / r.height }; };
      c.addEventListener("pointerdown", e => { drawing = true; c.setPointerCapture(e.pointerId); lastP = pos(e); x.beginPath(); x.arc(lastP.x, lastP.y, size / 2, 0, 7); x.fillStyle = col; x.fill(); });
      c.addEventListener("pointermove", e => { if (!drawing) return; const p = pos(e); x.strokeStyle = col; x.lineWidth = size; x.beginPath(); x.moveTo(lastP.x, lastP.y); x.lineTo(p.x, p.y); x.stroke(); lastP = p; });
      c.addEventListener("pointerup", () => { drawing = false; });
      $$("[data-c]", w.body).forEach(b => b.addEventListener("click", () => { col = b.dataset.c; $$("[data-c]", w.body).forEach(y => y.classList.toggle("on", y === b)); }));
      $("input[type=range]", w.body).addEventListener("input", e => { size = +e.target.value; });
      $("[data-clear]", w.body).addEventListener("click", () => { x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); });
      $("[data-save]", w.body).addEventListener("click", async () => {
        const n = await ask(w, "Save picture as:", "Drawing.png", "Save");
        if (!n) return;
        try { fs.write(fs.norm(n.endsWith(".png") ? n : n + ".png", HOME + "/Pictures"), { src: c.toDataURL("image/png") }); notify("Saved", `${n} is in Pictures.`, I.paint); }
        catch (e) { notify("Couldn't save", e.message, I.paint); }
      });
      w.setTitle("Untitled — Paint");
    },
  };

  /* ── Mines (installable) ── */
  APPS.mines = {
    name: "Mines", icon: I.mines, w: 380, h: 470, installable: true, desc: "Clear the field without hitting a mine", keywords: "game minesweeper",
    mount(w) {
      const N = 9, M = 10;
      w.body.innerHTML = `<div class="toolbar"><span data-info style="flex:1"></span><button class="tbtn primary" data-new>New game</button></div><div class="mines"><div class="mgrid" style="grid-template-columns:repeat(${N},30px)"></div></div>`;
      let cells, over, opened, flags;
      const grid = $(".mgrid", w.body), info = $("[data-info]", w.body);
      const nb = i => { const r = Math.floor(i / N), c = i % N, o = []; for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) { const rr = r + dr, cc = c + dc; if ((dr || dc) && rr >= 0 && rr < N && cc >= 0 && cc < N) o.push(rr * N + cc); } return o; };
      const place = safe => {
        const avoid = new Set([safe, ...nb(safe)]);
        let n = 0; while (n < M) { const i = Math.floor(Math.random() * N * N); if (!cells[i].mine && !avoid.has(i)) { cells[i].mine = true; n++; } }
        cells.forEach((c, i) => { c.n = nb(i).filter(j => cells[j].mine).length; });
      };
      const reset = () => { cells = Array.from({ length: N * N }, () => ({ mine: false, open: false, flag: false, n: 0 })); over = false; opened = 0; flags = 0; draw(); };
      const draw = () => {
        grid.innerHTML = cells.map((c, i) => `<button data-i="${i}" class="${c.open ? "open" : ""} ${c.open && c.mine ? "boom" : ""} ${c.open && c.n ? "n" + c.n : ""}">${c.open ? (c.mine ? "✹" : c.n || "") : c.flag ? "⚑" : ""}</button>`).join("");
        info.textContent = over ? (over === "win" ? "Cleared! 🎉" : "Boom. Try again.") : `${M - flags} mines left`;
        $$("button", grid).forEach(b => {
          b.addEventListener("click", () => openCell(+b.dataset.i));
          b.addEventListener("contextmenu", e => { e.preventDefault(); const c = cells[+b.dataset.i]; if (over || c.open) return; c.flag = !c.flag; flags += c.flag ? 1 : -1; draw(); });
        });
      };
      const openCell = i => {
        if (over) return;
        if (!opened) place(i);
        const c = cells[i]; if (c.open || c.flag) return;
        if (c.mine) { cells.forEach(x => { if (x.mine) x.open = true; }); over = "lose"; return draw(); }
        const stack = [i];
        while (stack.length) { const j = stack.pop(), x = cells[j]; if (x.open || x.flag) continue; x.open = true; opened++; if (!x.n) nb(j).forEach(k => { if (!cells[k].open) stack.push(k); }); }
        if (opened === N * N - M) over = "win";
        draw();
      };
      $("[data-new]", w.body).addEventListener("click", reset);
      reset();
    },
  };

  /* ── Welcome (as on the live USB) ── */
  APPS.welcome = {
    name: "Welcome", icon: I.welcome, w: 640, h: 420, single: true, hidden: true,
    mount(w) {
      w.body.innerHTML = `<div class="welcome"><div class="brand"><img src="../assets/logo.svg" alt=""><span>btogs<b>OS</b></span></div>
        <div><h2>Welcome</h2><p style="margin:4px 0 0;color:var(--muted)">A Debian system, cut to fit. This is the web version: try it right here, or walk through the installer.</p></div>
        <div class="choices"><button class="choice" data-try>${I.files}<b>Try btogsOS</b>Use the desktop: open apps from the dock, the menu (bottom left) or a right-click on the desktop.</button>
        <button class="choice" data-install>${I.install}<b>Install btogsOS</b>See the guided installer. In this web version it only pretends: nothing is written anywhere.</button></div>
        <p style="margin:0;color:var(--muted);font-size:12px">Want the real thing? <button class="linkish" data-get>Download the ISO ↗</button></p></div>`;
      $("[data-try]", w.body).addEventListener("click", () => WM.close(w));
      $("[data-install]", w.body).addEventListener("click", () => { WM.close(w); WM.open("installer"); });
      $("[data-get]", w.body).addEventListener("click", () => window.open("https://btogs100.github.io/btogsos/#download", "_blank", "noopener"));
    },
  };

  /* ── Installer (pretend) ── */
  APPS.installer = {
    name: "Install btogsOS", icon: I.install, w: 760, h: 520, single: true, keywords: "calamares setup",
    mount(w) {
      const steps = ["Welcome", "Location", "Keyboard", "Partitions", "Users", "Summary", "Install", "Finish"];
      const st = { i: 0, tz: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC", kb: "English (US)", part: "erase", name: "", user: "", pw: "", pw2: "", host: "btogsos" };
      w.body.innerHTML = `<div class="wiz"><div class="steps"></div><div class="pane"></div></div>`;
      const pane = $(".pane", w.body);
      const render = () => {
        $(".steps", w.body).innerHTML = steps.map((s, i) => `<div class="${i < st.i ? "done" : i === st.i ? "cur" : ""}">${s}</div>`).join("");
        const s = steps[st.i]; let body = "";
        if (s === "Welcome") body = `<h3>Welcome to the btogsOS installer</h3><p>This web version walks through the same steps as the real installer, but writes nothing. On a real PC it checks power and space first, and offers to install next to an existing system like Ubuntu.</p>`;
        if (s === "Location") body = `<h3>Location</h3><label>Time zone<input data-f="tz" value="${esc(st.tz)}"></label>`;
        if (s === "Keyboard") body = `<h3>Keyboard</h3><label>Layout<select data-f="kb">${["English (US)", "English (UK)", "Deutsch", "Español", "Français", "Português (Brasil)"].map(k => `<option ${k === st.kb ? "selected" : ""}>${k}</option>`).join("")}</select></label><label>Test it<input placeholder="Type here"></label>`;
        if (s === "Partitions") body = `<h3>Where should btogsOS go?</h3><p>Disk: 32 GB eMMC (example)</p>
          ${[["erase", "Erase disk", "Everything on the disk is replaced by btogsOS."], ["along", "Install alongside", "Keep the system that's there (e.g. Ubuntu) and pick one at start-up."], ["manual", "Manual partitioning", "For people who know their partitions."]]
            .map(([v, t, d]) => `<label style="flex-direction:row;display:flex;gap:10px;align-items:flex-start;color:var(--text)"><input type="radio" name="part" value="${v}" ${st.part === v ? "checked" : ""}><span><b style="color:var(--strong)">${t}</b><br>${d}</span></label>`).join("")}
          <div class="disk">${st.part === "along" ? '<div style="width:4%;background:#6B6E74">EFI</div><div style="width:52%;background:#E95420">Ubuntu 24 GB</div><div style="flex:1;background:#FF7A1A">btogsOS 15 GB</div>' : '<div style="width:4%;background:#6B6E74">EFI</div><div style="flex:1;background:#FF7A1A">btogsOS 31 GB</div>'}</div>`;
        if (s === "Users") body = `<h3>Who will use this computer?</h3><label>Your name<input data-f="name" value="${esc(st.name)}"></label><label>Login name<input data-f="user" value="${esc(st.user)}"></label>
          <label>Computer name<input data-f="host" value="${esc(st.host)}"></label><label>Password<input type="password" data-f="pw" value="${esc(st.pw)}"></label><label>Repeat password<input type="password" data-f="pw2" value="${esc(st.pw2)}"></label><div data-err style="color:#E5534B"></div>`;
        if (s === "Summary") body = `<h3>Summary</h3><p>Time zone: ${esc(st.tz)}<br>Keyboard: ${esc(st.kb)}<br>Disk: ${{ erase: "erase and use the whole disk", along: "install next to the existing system", manual: "manual" }[st.part]}<br>User: ${esc(st.user)} on ${esc(st.host)}</p><p style="color:var(--muted)">Pressing Install starts the (pretend) install.</p>`;
        if (s === "Install") body = `<h3>Installing…</h3><p data-msg>Preparing</p><div class="bar" style="height:6px"><i></i></div>`;
        if (s === "Finish") body = `<h3>All done (pretend)</h3><p>On a real PC, btogsOS would now be installed. This web version didn't write anything.</p><p><button class="linkish" data-get>Get the real ISO ↗</button></p>`;
        const last = s === "Finish", installing = s === "Install";
        pane.innerHTML = body + `<div class="nav">${st.i && !installing && !last ? '<button class="tbtn" data-back>Back</button>' : ""}${installing ? "" : `<button class="tbtn primary" data-next>${last ? "Done" : s === "Summary" ? "Install" : "Next"}</button>`}</div>`;
        $$("[data-f]", pane).forEach(i => i.addEventListener("input", () => { st[i.dataset.f] = i.value; if (i.dataset.f === "name" && !st.userTouched) { st.user = i.value.toLowerCase().replace(/[^a-z0-9]/g, "").slice(0, 16); const u = $('[data-f="user"]', pane); if (u) u.value = st.user; } if (i.dataset.f === "user") st.userTouched = true; }));
        $$("input[name=part]", pane).forEach(r => r.addEventListener("change", () => { st.part = r.value; render(); }));
        $("[data-back]", pane)?.addEventListener("click", () => { st.i--; render(); });
        $("[data-get]", pane)?.addEventListener("click", () => window.open("https://btogs100.github.io/btogsos/#download", "_blank", "noopener"));
        $("[data-next]", pane)?.addEventListener("click", () => {
          if (s === "Users") {
            const err = !st.name ? "Enter your name." : !/^[a-z][a-z0-9-]{0,31}$/.test(st.user) ? "Login name: lowercase letters and digits, starting with a letter." : !st.pw ? "Choose a password." : st.pw !== st.pw2 ? "The passwords don't match." : "";
            if (err) { $("[data-err]", pane).textContent = err; return; }
          }
          if (last) return WM.close(w);
          st.i++; render();
          if (steps[st.i] === "Install") {
            const msgs = ["Partitioning", "Copying files", "Copying files", "Setting up the system", "Installing the boot loader (signed shim + GRUB)", "Creating your user", "Cleaning up"];
            let pct = 0;
            const t = setInterval(() => {
              pct += 4; $(".bar i", pane).style.width = pct + "%"; $("[data-msg]", pane).textContent = msgs[Math.min(msgs.length - 1, Math.floor(pct / 100 * msgs.length))] + "…";
              if (pct >= 100) { clearInterval(t); st.i++; render(); }
            }, 160);
            w.timers.push(t);
          }
        });
      };
      render();
    },
  };

  /* descriptions for Discover */
  Object.assign(APPS.files, { desc: "Browse and organise your files" });
  Object.assign(APPS.browser, { desc: "Browse the web" });
  Object.assign(APPS.terminal, { desc: "Type commands" });
  Object.assign(APPS.editor, { desc: "Write and edit text files" });

  /* ═══ apply settings ═══ */
  function applySettings() {
    document.body.dataset.mode = S.mode;
    document.body.classList.toggle("noeffects", !S.effects);
    if (S.wallpaper === "custom") { const src = store.get("customWall", null); if (src) WALLS.custom = { name: "Your picture", dark: `url('${src}')`, light: `url('${src}')` }; else S.wallpaper = "glow"; }
    const wall = WALLS[S.wallpaper] || WALLS.glow;
    desk.style.background = `${wall[S.mode]} center / cover no-repeat`;
    closeMenu(); closePop();
    renderDock();
    WM.wins.forEach(w => { WM.decorate(w); if (w.max) WM.fit(w); });
  }
  on("apps", () => { if (!menuEl.hidden) openMenu(); });

  /* ═══ start ═══ */
  applySettings();
  const first = !store.get("seen", false);
  if (!EMBED) boot(1400, true);
  else if (first) setTimeout(() => WM.open("welcome"), 200);
  else setTimeout(() => WM.open("files"), 200);
  store.set("seen", true);
  window.btos = { WM, fs, set, openMenu, closeMenu, S: () => S }; // for tests and the curious
})();
