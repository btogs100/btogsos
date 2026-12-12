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
  const pages = ["home", "editions", "preview", "extras", "download", "docs"];
  function show(tab) {
    let anchor = null;
    if (tab === "papers" || tab === "cursors") { anchor = tab; tab = "extras"; }   // old links
    if (!pages.includes(tab)) tab = "home";
    pages.forEach(p => { $("#" + p).hidden = p !== tab; });
    $$(".tabs a").forEach(a => a.setAttribute("aria-selected", String(a.dataset.tab === tab)));
    document.title = (tab === "home" ? "" : $(".tabs a[data-tab=" + tab + "]").textContent + " · ") + "btogsOS — Linux, cut to fit.";
    if (tab === "preview") desktop.start();
    if (tab === "extras") extrasSizes();
    if (anchor) requestAnimationFrame(() => document.getElementById(anchor)?.scrollIntoView());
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

  /* ── Extras: real sizes and the version, from the manifests CI writes ── */
  let sizesDone = false;
  function fmt(n) { return n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB"; }
  async function extrasSizes() {
    if (sizesDone) return; sizesDone = true;
    const get = u => fetch(u, { cache: "no-cache" }).then(r => r.ok ? r.json() : null).catch(() => null);
    const [m, a] = await Promise.all([get("extras/manifest.json"), get("extras/manifest-arch.json")]);
    const files = Object.assign({}, m?.files || {});
    for (const [f, n] of Object.entries(a || {})) files["apps/" + f] = n;
    if (m?.version) { const v = $("[data-extras-version]"); v.textContent = "From btogsOS " + m.version + "."; v.hidden = false; }
    $$("[data-size]").forEach(el => { const n = files[el.dataset.size]; if (n) el.textContent = fmt(n); });
    $$("[data-sizes]").forEach(el => {
      const b = el.dataset.sizes, parts = [[".deb", b + ".deb"], ["Arch", b + ".pkg.tar.zst"], ["any Linux", b + ".tar.gz"]]
        .map(([k, f]) => files["apps/" + f] ? k + " " + fmt(files["apps/" + f]) : null).filter(Boolean);
      el.textContent = parts.join(" · ");
    });
    // hide a download that isn't published (yet), rather than offer a broken link
    $$("#extras a[download]").forEach(link => {
      const rel = link.getAttribute("href").replace(/^extras\//, "");
      if (m && !(rel in files)) link.hidden = true;
    });
  }

  /* ── site light/dark ───────────────────────────────────────────── */
  const root = document.documentElement;
  const prefersLight = window.matchMedia && matchMedia("(prefers-color-scheme: light)").matches;
  root.dataset.theme = store.get("btos-theme", prefersLight ? "light" : "dark");
  $("#siteMode").addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    store.set("btos-theme", root.dataset.theme);
  });

  /* ── desktop preview: the web desktop in os/, loaded on first visit ── */
  const frame = $("#osFrame");
  const desktop = { start() { if (!frame.src) frame.src = frame.dataset.src; } };
  $("#osFull").addEventListener("click", () => {
    desktop.start();
    const f = frame.requestFullscreen || frame.webkitRequestFullscreen;
    if (f) f.call(frame); else window.open("os/", "_blank");
  });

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

  /* ── Arch edition (rolling "arch-latest" pre-release) ── */
  fetch("https://api.github.com/repos/btogs100/btogsos/releases/tags/arch-latest", { headers: { Accept: "application/vnd.github+json" } })
    .then(r => (r.ok ? r.json() : Promise.reject(r.status)))
    .then(rel => {
      const iso = (rel.assets || []).find(a => a.name === "btogsos-arch-x86_64.iso");
      const m = String(rel.name || "").match(/(\d+\.\d+\.\d+)/);
      if (m) $$("[data-arch-version]").forEach(e => { e.textContent = m[1]; });
      const info = $("[data-arch-info]");
      if (info && iso) {
        const gb = (iso.size / 1073741824).toFixed(1);
        const day = new Date(iso.updated_at || rel.published_at).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
        info.textContent = `64-bit PC (x86_64) · ${gb} GB · built ${day}`;
      }
    })
    .catch(status => {
      if (status !== 404) return;               // offline: keep the link as it is
      const btn = $("[data-arch-iso]"), info = $("[data-arch-info]");
      if (btn) { btn.setAttribute("aria-disabled", "true"); btn.textContent = "First build in progress"; }
      if (info) info.textContent = "The first Arch ISO is still being built and tested. Check back soon.";
    });

  show(location.hash.slice(1) || "home");
})();
