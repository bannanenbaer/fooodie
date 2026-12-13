// SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
//
// SPDX-License-Identifier: AGPL-3.0-or-later

// Fooodie dashboard card for installs with the app only (the integration brings the card itself).
// Put this file once into /config/www/ and add /local/fooodie-loader.js as a dashboard resource (JavaScript module).
// It never needs an update: it opens an Ingress session for the logged-in Home Assistant user – the same session the
// card uses afterwards – and loads card.js from the installed app, so the card always matches the app's version.
// No direct port and no key: everything goes through Home Assistant.
(() => {
  if (window.__fooodieLoader) return;
  window.__fooodieLoader = true;
  const pause = (ms) => new Promise((ok) => setTimeout(ok, ms));
  // a websocket call Home Assistant leaves unanswered must not hold the loader for ever
  const deadline = (promise, ms = 15000) => {
    let timer;
    return Promise.race([promise, new Promise((_, no) => { timer = setTimeout(() => no(new Error("no answer")), ms); })])
      .finally(() => clearTimeout(timer));
  };
  const homeAssistant = async () => {
    for (let i = 0; i < 600; i++) {                     // the frontend connects after the resources load: up to a minute
      const root = document.querySelector("home-assistant");
      const h = root && root.hass;
      if (h && h.callWS && h.panels) return h;
      await pause(100);
    }
    throw new Error("Home Assistant is not ready");
  };
  const load = async () => {
    if (customElements.get("fooodie-card")) return;    // already there (the integration, or a second copy of this file)
    const h = await homeAssistant();
    // the app's sidebar panel: "app" with config.addon since Home Assistant 2026.2, before that "custom" with config.ingress
    const slugOf = (x) => String((x && x.config && (x.config.addon || x.config.ingress)) || "");
    const panel = Object.values(h.panels).find((x) => x && ["app", "custom"].includes(x.component_name)
      && /(?:^|_)fooodie$/.test(slugOf(x)));
    if (!panel) throw new Error("no Fooodie app panel – is the app installed and its sidebar entry not admin-only?");
    const slug = slugOf(panel);
    // supervisor/ingress/* came with Home Assistant 2026.11; before that supervisor/api did the same (for every user)
    const ask = async (current, older) => {
      try {
        return await deadline(h.callWS(current));
      } catch (e) {
        return deadline(h.callWS(older));
      }
    };
    const base = (await ask({ type: "supervisor/ingress/info", slug },
      { type: "supervisor/api", endpoint: `/addons/${slug}/info`, method: "get" })).ingress_url;
    if (!/^\/api\/hassio_ingress\/[^/]+\/$/.test(String(base || ""))) throw new Error("no Ingress address");
    const session = (await ask({ type: "supervisor/ingress/session", slug },
      { type: "supervisor/api", endpoint: "/ingress/session", method: "post" })).session;
    document.cookie = `ingress_session=${session};path=/api/hassio_ingress/;SameSite=Strict${location.protocol === "https:" ? ";Secure" : ""}`;
    // the card takes this session over (window.__fooodieIngress, see _ingressBase in card.js) and renews it itself
    window.__fooodieIngress = Object.assign(window.__fooodieIngress || {},
      { base, session, checked: Date.now(), failed: 0, pending: null });
    await import(new URL(`${base}card.js`, location.origin).href);     // absolute: resolves from any module
  };
  window.__fooodieLoaded = load().catch((e) => {
    console.warn("Fooodie card loader:", (e && e.message) || e);
    window.__fooodieLoader = false;                    // a later page load tries again
  });
})();
