/* btogsOS website: tabs + an interactive sketch of the desktop. No dependencies. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const store = {
    get(k, d) { try { return localStorage.getItem(k) ?? d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode */ } },
  };

  /* ── tabs (hash routing, works on any static host) ─────────────── */
  const pages = ["home", "preview", "download", "docs"];
  function show(tab) {
    if (!pages.includes(tab)) tab = "home";
    pages.forEach(p => { $("#" + p).hidden = p !== tab; });
    $$(".tabs a").forEach(a => a.setAttribute("aria-selected", String(a.dataset.tab === tab)));
    document.title = (tab === "home" ? "" : $(".tabs a[data-tab=" + tab + "]").textContent + " · ") + "btogsOS — A Debian system, cut to fit.";
    if (tab === "preview") desktop.start();
  }
  document.addEventListener("click", e => {
    const a = e.target.closest("a[data-tab]");
    if (!a) return;
    e.preventDefault();
    history.pushState(null, "", "#" + a.dataset.tab);
    show(a.dataset.tab);
    window.scrollTo({ top: 0 });
  });
  window.addEventListener("popstate", () => show(location.hash.slice(1)));

  /* ── site light/dark ───────────────────────────────────────────── */
  const root = document.documentElement;
  const prefersLight = window.matchMedia && matchMedia("(prefers-color-scheme: light)").matches;
  root.dataset.theme = store.get("btos-theme", prefersLight ? "light" : "dark");
  $("#siteMode").addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    store.set("btos-theme", root.dataset.theme);
  });

  /* ── icons: simple original tiles (no third-party logos) ───────── */
  const tile = (bg, glyph, bg2) =>
    `<svg viewBox="0 0 48 48" aria-hidden="true"><defs><linearGradient id="g${bg.slice(1)}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${bg}"/><stop offset="1" stop-color="${bg2 || bg}"/></linearGradient></defs>
      <rect x="3" y="3" width="42" height="42" rx="10" fill="url(#g${bg.slice(1)})"/>${glyph}</svg>`;
  const folderSvg = (mark = "") =>
    `<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M5 12a3 3 0 0 1 3-3h11l4 4h17a3 3 0 0 1 3 3v3H5z" fill="#C4560A"/>
      <rect x="5" y="16" width="38" height="24" rx="3" fill="#FF7A1A"/><rect x="5" y="16" width="38" height="3" fill="#FF9447"/>${mark}</svg>`;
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
    pdf: tile("#C9CBCF", `<path d="M16 12h12l6 6v18H16z" fill="#fff"/><path d="M19 23h10M19 27h10M19 31h7" stroke="#9A9DA3" stroke-width="2"/>`, "#9A9DA3"),
    launcher: `<img src="assets/launcher.svg" alt="" width="34" height="34">`,
    grid: `<svg viewBox="0 0 48 48" aria-hidden="true"><g fill="currentColor">${[0, 1, 2].map(r => [0, 1, 2].map(c =>
      `<rect x="${9 + c * 11}" y="${9 + r * 11}" width="8" height="8" rx="2" ${r === 1 && c === 1 ? 'fill="#FF7A1A"' : ""}/>`).join("")).join("")}</g></svg>`,
    wifi: `<svg viewBox="0 0 16 16"><path d="M1.5 6a9.5 9.5 0 0 1 13 0M4 8.7a6 6 0 0 1 8 0M6.4 11.2a2.6 2.6 0 0 1 3.2 0" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/><circle cx="8" cy="13.4" r="1.1" fill="currentColor"/></svg>`,
    vol: `<svg viewBox="0 0 16 16"><path d="M2 6h3l4-3v10L5 10H2z" fill="currentColor"/><path d="M11 5.5a4 4 0 0 1 0 5M12.8 3.6a6.5 6.5 0 0 1 0 8.8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>`,
    bat: `<svg viewBox="0 0 16 16"><rect x="1.5" y="4.5" width="12" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.3"/><rect x="3" y="6" width="7" height="4" rx=".5" fill="currentColor"/><rect x="14" y="6.5" width="1.3" height="3" rx=".5" fill="currentColor"/></svg>`,
    min: `<svg viewBox="0 0 12 12"><path d="M2 6.5h8" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>`,
    max: `<svg viewBox="0 0 12 12"><rect x="2" y="2" width="8" height="8" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>`,
    close: `<svg viewBox="0 0 12 12"><path d="M2.5 2.5l7 7M9.5 2.5l-7 7" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>`,
  };
  const smallFolder = `<svg viewBox="0 0 48 48"><path d="M5 12a3 3 0 0 1 3-3h11l4 4h17a3 3 0 0 1 3 3v21a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3z" fill="#FF7A1A"/></svg>`;

  /* ── apps ──────────────────────────────────────────────────────── */
  const APPS = {
    files:    { name: "Files", title: "Home — Dolphin", icon: I.files, w: 620, h: 380, body: filesBody },
    browser:  { name: "Web Browser", title: "btogsOS — Firefox ESR", icon: I.browser, w: 640, h: 400, body: browserBody },
    terminal: { name: "Terminal", title: "~ : bash — Konsole", icon: I.terminal, w: 540, h: 320, body: termBody },
    editor:   { name: "Text Editor", title: "notes.txt — Kate", icon: I.editor, w: 520, h: 340, body: editorBody },
    store:    { name: "Discover", title: "Discover", icon: I.store, w: 580, h: 380, body: storeBody },
    settings: { name: "BtOS Settings", title: "BtOS Settings", icon: I.settings, w: 600, h: 380, body: settingsBody },
    monitor:  { name: "System Monitor", title: "System Monitor", icon: I.monitor, w: 520, h: 320, body: monitorBody },
    calc:     { name: "Calculator", title: "KCalc", icon: I.calc, w: 280, h: 340, body: calcBody },
    images:   { name: "Image Viewer", title: "Gwenview", icon: I.images, w: 520, h: 340, body: imagesBody },
    pdf:      { name: "Documents", title: "Okular", icon: I.pdf, w: 520, h: 360, body: pdfBody },
  };
  const PINNED = ["files", "browser", "terminal", "editor", "store", "settings"];

  function filesBody() {
    const side = [["user-home", "Home", 1], ["d", "Documents"], ["d", "Downloads"], ["d", "Pictures"], ["t", "Trash"]]
      .map(([, n, s]) => `<div class="${s ? "sel" : ""}">${smallFolder}${n}</div>`).join("");
    const items = ["Documents", "Downloads", "Music", "Pictures", "Videos", "Desktop", "Templates", "Public"]
      .map(n => `<div class="fi">${folderSvg()}<span>${n}</span></div>`).join("");
    return `<div class="body files"><div class="side">${side}</div><div class="main">${items}</div></div>`;
  }
  function browserBody() {
    const t = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    return `<div class="body browser"><div class="urlbar"><div>file:///usr/share/btogsos/startpage/index.html</div></div>
      <div class="startpage"><div><div class="t">${t}</div><div class="s">Search the web</div></div></div></div>`;
  }
  function termBody() {
    return `<div class="body"><div class="term">
<span class="p">btogsos@btogsos</span>:<span class="c">~</span>$ btosctl preset macos<br>
Saved ~/.config/btogsosrc<br><span class="g">Applied now:</span> dock theme (medium corners, dot indicator), dock layout, start menu, tray and clock<br>
<span class="p">btogsos@btogsos</span>:<span class="c">~</span>$ cat /etc/os-release | head -2<br>
PRETTY_NAME="btogsOS 0.1.8"<br>NAME="btogsOS"<br>
<span class="p">btogsos@btogsos</span>:<span class="c">~</span>$ <span class="cursor"></span></div></div>`;
  }
  function editorBody() {
    return `<div class="body"><div class="term" style="background:var(--d-base);color:var(--d-text)">
1  A Debian system, cut to fit.<br>2<br>3  - dock: subtle corners<br>4  - accent: <span style="color:var(--d-accent)">orange</span> + <span style="color:var(--d-focus)">cyan</span><br>5  - no top bar<span class="cursor"></span></div></div>`;
  }
  function storeBody() {
    const rows = [["browser", "Firefox ESR", "Web browser · installed"], ["editor", "Kate", "Text editor · installed"], ["images", "Gwenview", "Image viewer · installed"], ["calc", "KCalc", "Calculator · installed"]]
      .map(([i, n, d], k) => `<div class="app">${I[i]}<div><b>${n}</b><span>${d}</span></div><button>${k === 0 ? "Update" : "Open"}</button></div>`).join("");
    return `<div class="body store"><div class="main">${rows}</div></div>`;
  }
  function settingsBody() {
    return `<div class="body settings"><div class="side"><div>Presets</div><div class="sel">Dock</div><div>Tray &amp; Clock</div><div>Start Menu</div><div>Appearance</div><div>Software</div><div>Drivers</div></div>
      <div class="main"><h4>BtOS Dock</h4>
      <div class="row">Position <span class="pill">Bottom</span></div><div class="row">Corners <span class="pill">Subtle (8 px)</span></div>
      <div class="row">Indicator <span class="pill">Orange, cyan for the active app</span></div><div class="row">Visibility <span class="pill">Always visible</span></div>
      <p style="margin:4px 0 0;color:var(--d-muted);font-size:11.5px">Use the Layout menu above the preview to switch presets.</p></div></div>`;
  }
  function monitorBody() {
    const bars = Array.from({ length: 28 }, (_, i) => 20 + Math.round(30 * Math.abs(Math.sin(i * .7))) + (i % 5) * 4);
    return `<div class="body" style="padding:16px;flex-direction:column;gap:10px"><b style="color:var(--d-strong)">Memory: 0.9 of 3.7 GiB</b>
      <div style="display:flex;align-items:end;gap:3px;height:120px">${bars.map(h => `<div style="flex:1;height:${h}%;background:var(--d-focus);opacity:.75;border-radius:2px"></div>`).join("")}</div>
      <span style="color:var(--d-muted)">CPU · Celeron N4020 · 2 cores</span></div>`;
  }
  function calcBody() {
    const keys = "7894561230.=".split("").concat(["+", "−", "×", "÷"]);
    return `<div class="body" style="flex-direction:column;padding:12px;gap:8px"><div style="text-align:right;font-size:28px;color:var(--d-strong);padding:6px 8px;border:1px solid var(--d-border);border-radius:6px">42</div>
      <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px;flex:1">${keys.map(k => `<div style="display:grid;place-items:center;border:1px solid var(--d-border);border-radius:6px;background:var(--d-win);${k === "=" ? "background:var(--d-accent);color:var(--d-on);border:0" : ""}">${k}</div>`).join("")}</div></div>`;
  }
  function imagesBody() {
    return `<div class="body" style="background:#111;display:grid;place-items:center"><img src="assets/wall-dark.jpg" alt="" style="max-width:92%;max-height:88%;border-radius:4px"></div>`;
  }
  function pdfBody() {
    return `<div class="body" style="background:var(--d-side);justify-content:center;padding:14px;overflow:auto"><div style="background:#fff;color:#2B2D31;width:min(320px,90%);padding:22px;border-radius:2px;box-shadow:0 4px 18px rgba(0,0,0,.25);font-size:11px">
      <b style="font-size:15px">btogsOS release notes</b><p>0.1.8: firmware for AMD, NVIDIA and more Wi-Fi; boot messages entry. 0.1.7: boots in VirtualBox, BIOS and UEFI. 0.1.6: Secure Boot fix. 0.1.5: new boot menu theme.</p><p>0.1.4: start menus fixed, Secure Boot support, opt-in NVIDIA driver with key enrollment.</p><p>0.1.3: NVIDIA option. 0.1.2: review fixes. 0.1.1: cyan accent, welcome wizard.</p></div></div>`;
  }

  /* ── presets (mirrors btos/config.py) ──────────────────────────── */
  const PRESETS = {
    btogsos: { dock: "bottom", radius: 8, indicator: "dot", color: "duo", tray: "dock", divider: true, launcher: "start", launcherIcon: "launcher", menu: "compact", small: false },
    windows: { dock: "fill-bottom", radius: 0, indicator: "line", color: "duo", tray: "dock", divider: false, launcher: "start", launcherIcon: "launcher", menu: "compact", small: true },
    macos:   { dock: "bottom", radius: 14, indicator: "dot", color: "neutral", tray: "floating", divider: false, launcher: "start", launcherIcon: "grid", menu: "grid", small: false },
    ubuntu:  { dock: "fill-left", radius: 0, indicator: "dot", color: "duo", tray: "floating", divider: false, launcher: "end", launcherIcon: "grid", menu: "grid", small: false },
  };

  /* ── desktop model ─────────────────────────────────────────────── */
  const desktop = {
    started: false, z: 10, wins: {}, focused: null,
    cfg: { preset: "btogsos", menu: "compact", mode: "dark", buttons: "right", effects: true },
    el: null,

    start() {
      if (this.started) return;
      this.started = true;
      this.el = $("#desk");
      const bind = (id, key, after) => $(id).addEventListener("change", e => {
        this.cfg[key] = e.target.type === "checkbox" ? e.target.checked : e.target.value;
        if (after) after(e.target.value);
        this.render();
      });
      bind("#pPreset", "preset", v => { this.cfg.menu = PRESETS[v].menu; $("#pMenu").value = this.cfg.menu; });
      bind("#pMenu", "menu"); bind("#pMode", "mode"); bind("#pButtons", "buttons"); bind("#pEffects", "effects");
      this.el.addEventListener("pointerdown", e => {
        if (!e.target.closest(".menu, .dock, .traywidget")) this.closeMenu();
      });
      document.addEventListener("keydown", e => { if (e.key === "Escape") this.closeMenu(); });
      this.render();
      this.open("files", 70, 40);
      this.open("terminal", 330, 170);
      setInterval(() => this.tick(), 15000);
    },

    render() {
      const c = this.cfg, p = PRESETS[c.preset];
      this.el.dataset.mode = c.mode;
      this.el.classList.toggle("noeffects", !c.effects);
      this.el.style.setProperty("--d-radius", p.radius + "px");
      this.renderDock(p);
      $$(".win", this.el).forEach(w => this.decorate(w));
      if (!$("#menu").hidden) this.openMenu();
    },

    renderDock(p) {
      const dock = $("#dock"), running = Object.keys(this.wins);
      dock.className = `dock glass ${p.dock} ${p.indicator === "line" ? "line" : ""} ${p.color === "neutral" ? "neutral" : ""} ${p.small ? "small" : ""}`;
      const launcherBtn = `<button class="di" data-launcher aria-label="Start menu">${p.launcherIcon === "grid" ? I.grid : I.launcher}</button>`;
      const apps = PINNED.map(id => `<button class="di ${this.focused === id ? "active" : ""}" data-app="${id}" title="${APPS[id].name}" aria-label="${APPS[id].name}">${APPS[id].icon}${running.includes(id) ? '<span class="dot"></span>' : ""}</button>`).join("");
      const tray = `<div class="tray">${I.wifi}${I.vol}${I.bat}<div class="clock" data-clock></div></div>`;
      let html = "";
      if (p.dock === "fill-left") html = apps + '<span class="spacer"></span>' + launcherBtn;
      else if (p.dock === "fill-bottom") html = launcherBtn + apps + '<span class="spacer"></span>' + (p.tray === "dock" ? tray : "");
      else html = launcherBtn + apps + (p.tray === "dock" ? (p.divider ? '<span class="divider"></span>' : "") + tray : "");
      dock.innerHTML = html;
      const tw = $("#trayWidget");
      tw.hidden = p.tray !== "floating";
      tw.className = "traywidget glass";
      tw.innerHTML = p.tray === "floating" ? tray : "";
      $$("[data-app]", dock).forEach(b => b.addEventListener("click", () => this.toggleApp(b.dataset.app)));
      $("[data-launcher]", dock).addEventListener("click", () => ($("#menu").hidden ? this.openMenu() : this.closeMenu()));
      this.tick();
    },

    tick() {
      const now = new Date();
      $$("[data-clock]", this.el).forEach(c => {
        c.innerHTML = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) +
          (this.cfg.preset === "windows" ? `<small>${now.toLocaleDateString()}</small>` : "");
      });
    },

    /* start menus */
    openMenu() {
      const m = $("#menu"), style = this.cfg.menu, p = PRESETS[this.cfg.preset];
      m.className = `menu glass ${style}`;
      const allApps = Object.keys(APPS);
      const appBtn = id => `<button class="app-i" data-open="${id}">${APPS[id].icon}<span>${APPS[id].name}</span></button>`;
      const power = `<div class="power"><span class="user"><span class="avatar">B</span>btogsos</span>
        <button data-act>⏾ Sleep</button><button data-act>↻ Restart</button><button data-act>⏻ Shut down</button></div>`;
      if (style === "compact") {
        m.innerHTML = `<label class="search"><input placeholder="Search…" aria-label="Search applications"></label>
          <div class="sect">Pinned</div><div class="apps" data-list>${PINNED.map(appBtn).join("")}</div>
          <div class="sect">All applications</div><div class="apps">${allApps.filter(a => !PINNED.includes(a)).map(appBtn).join("")}</div>${power}`;
      } else if (style === "grid") {
        m.innerHTML = `<label class="search"><input placeholder="Search applications" aria-label="Search applications"></label>
          <div class="apps" data-list>${allApps.map(appBtn).join("")}</div>`;
      } else {
        m.innerHTML = allApps.map(id => `<button class="row" data-open="${id}">${APPS[id].icon}${APPS[id].name}</button>`).join("") +
          `<hr><button class="row" data-act>⏻ Leave…</button>`;
      }
      // position next to the launcher
      ["inset","left","right","top","bottom"].forEach(k => m.style[k] = "");
      if (style !== "grid") {
        const dockR = $("#dock").getBoundingClientRect(), deskR = this.el.getBoundingClientRect(), btn = $("[data-launcher]", this.el).getBoundingClientRect();
        if (p.dock === "fill-left") { m.style.left = (dockR.right - deskR.left + 6) + "px"; m.style.bottom = "8px"; }
        else {
          m.style.bottom = (deskR.bottom - dockR.top + 6) + "px";
          m.style.left = Math.max(6, Math.min(btn.left - deskR.left, deskR.width - (style === "list" ? 236 : 406))) + "px";
        }
      }
      m.hidden = false;
      $$("[data-open]", m).forEach(b => b.addEventListener("click", () => { this.closeMenu(); this.open(b.dataset.open); }));
      $$("[data-act]", m).forEach(b => b.addEventListener("click", () => this.closeMenu()));
      const input = $("input", m);
      if (input) {
        input.addEventListener("input", () => {
          const q = input.value.toLowerCase();
          $$(".app-i", m).forEach(b => { b.hidden = q && !APPS[b.dataset.open].name.toLowerCase().includes(q); });
        });
        setTimeout(() => input.focus({ preventScroll: true }), 30);
      }
    },
    closeMenu() { const m = $("#menu"); if (m) m.hidden = true; },

    /* windows */
    toggleApp(id) {
      const w = this.wins[id];
      if (!w) return this.open(id);
      if (w.classList.contains("minimized")) { w.classList.remove("minimized"); this.focus(id); }
      else if (this.focused === id) { w.classList.add("minimized"); this.focused = null; this.render(); }
      else this.focus(id);
    },
    open(id, x, y) {
      if (this.wins[id]) { this.wins[id].classList.remove("minimized"); return this.focus(id); }
      const a = APPS[id], desk = this.el.getBoundingClientRect();
      const scale = Math.min(1, desk.width / 1000);
      const w = document.createElement("div");
      w.className = "win";
      w.dataset.id = id;
      w.style.width = Math.round(a.w * scale) + "px";
      w.style.height = Math.round(a.h * scale) + "px";
      const n = Object.keys(this.wins).length;
      w.style.left = (x ?? 60 + n * 36) * scale + "px";
      w.style.top = (y ?? 30 + n * 28) * scale + "px";
      w.innerHTML = `<div class="titlebar"><span class="wslot"></span><span class="title">${a.title}</span><span class="wslot2"></span></div>${a.body()}`;
      $("#windows").appendChild(w);
      this.wins[id] = w;
      this.decorate(w);
      this.drag(w);
      w.addEventListener("pointerdown", () => this.focus(id));
      $(".titlebar", w).addEventListener("dblclick", () => w.classList.toggle("max"));
      this.focus(id);
    },
    decorate(w) {
      const btns = this.cfg.buttons === "right"
        ? ["min", "max", "close"] : ["close", "min", "max"];
      const html = `<span class="wbtns">${btns.map(b => `<button class="wb ${b}" data-wb="${b}" aria-label="${{ min: "Minimise", max: "Maximise", close: "Close" }[b]}">${I[b]}</button>`).join("")}</span>`;
      $(".wslot", w).innerHTML = this.cfg.buttons === "left" ? html : "";
      $(".wslot2", w).innerHTML = this.cfg.buttons === "right" ? html : "";
      $$("[data-wb]", w).forEach(b => b.addEventListener("click", e => {
        e.stopPropagation();
        const id = w.dataset.id;
        if (b.dataset.wb === "close") { w.remove(); delete this.wins[id]; if (this.focused === id) this.focused = null; this.render(); }
        else if (b.dataset.wb === "min") { w.classList.add("minimized"); this.focused = null; this.render(); }
        else w.classList.toggle("max");
      }));
    },
    focus(id) {
      this.focused = id;
      Object.entries(this.wins).forEach(([k, w]) => w.classList.toggle("focused", k === id));
      if (this.wins[id]) this.wins[id].style.zIndex = ++this.z;
      this.renderDock(PRESETS[this.cfg.preset]);
    },
    drag(w) {
      const bar = $(".titlebar", w);
      bar.addEventListener("pointerdown", e => {
        if (e.target.closest(".wb") || w.classList.contains("max")) return;
        const sx = e.clientX, sy = e.clientY, ox = w.offsetLeft, oy = w.offsetTop;
        const desk = this.el.getBoundingClientRect();
        bar.setPointerCapture(e.pointerId);
        const move = ev => {
          w.style.left = Math.max(-w.offsetWidth + 80, Math.min(desk.width - 80, ox + ev.clientX - sx)) + "px";
          w.style.top = Math.max(0, Math.min(desk.height - 40, oy + ev.clientY - sy)) + "px";
        };
        const up = () => { bar.removeEventListener("pointermove", move); bar.removeEventListener("pointerup", up); };
        bar.addEventListener("pointermove", move);
        bar.addEventListener("pointerup", up);
      });
    },
  };

  /* ── newest release: version, size, date (falls back to the text in the page) ── */
  fetch("https://api.github.com/repos/btogs100/btogsos/releases/latest", { headers: { Accept: "application/vnd.github+json" } })
    .then(r => (r.ok ? r.json() : Promise.reject(r.status)))
    .then(rel => {
      const v = String(rel.tag_name || "").replace(/^v/, "");
      const iso = (rel.assets || []).find(a => a.name === "btogsos-amd64.iso");
      if (v) $$("[data-rel-version], [data-version]").forEach(e => { e.textContent = v; });
      const info = $("[data-rel-info]");
      if (info && iso) {
        const gb = (iso.size / 1073741824).toFixed(1);
        const day = new Date(iso.updated_at || rel.published_at).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
        info.textContent = `64-bit PC (amd64) · ${gb} GB · built ${day}`;
      }
      // Source of exactly this ISO when the release has it; otherwise the button keeps
      // GitHub's zip of the newest source (always there).
      const src = (rel.assets || []).find(a => a.name === "btogsos-source.zip");
      const srcBtn = $("[data-src-zip]");
      if (srcBtn && src) srcBtn.href = src.browser_download_url;
      else if (srcBtn && rel.tag_name) srcBtn.href = `https://github.com/btogs100/btogsos/archive/refs/tags/${rel.tag_name}.zip`;
      const notes = $("[data-rel-notes]");
      if (notes && rel.html_url) notes.href = rel.html_url;
    })
    .catch(() => { /* offline or rate-limited: keep the built-in text */ });

  show(location.hash.slice(1) || "home");
})();
