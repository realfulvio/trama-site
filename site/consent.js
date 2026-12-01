/* Conversione Google Ads con consenso preventivo (linee guida cookie del Garante, 2021).
   Finché ADS_ID è vuoto lo script non fa nulla: niente banner, niente richieste a Google.
   Per attivarlo: ADS_ID ("AW-…") e CONVERSION_LABEL dall'azione di conversione "Download Trama". */
(() => {
  const ADS_ID = "";
  const CONVERSION_LABEL = "";
  const KEY = "tramastat-consent";
  const ASK_AGAIN_DAYS = 180; // un rifiuto vale sei mesi, poi si chiede di nuovo
  if (!/^AW-\d+$/.test(ADS_ID)) return;

  const it = document.documentElement.lang.startsWith("it");
  const privacy = document.querySelector("footer a[data-privacy]")?.getAttribute("href") || (it ? "/privacy/" : "/en/privacy/");
  const t = it ? {
    text: "Usiamo un cookie di Google Ads solo per contare quante persone scaricano Trama dopo aver cliccato un annuncio. Nessun altro tracciamento. Se rifiuti, il sito funziona allo stesso modo.",
    more: "Privacy e cookie", yes: "Accetta", no: "Rifiuta", close: "Chiudi senza accettare",
    label: "Consenso ai cookie", link: "Cookie"
  } : {
    text: "We use a Google Ads cookie only to count how many people download Trama after clicking an ad. No other tracking. If you decline, the site works the same.",
    more: "Privacy and cookies", yes: "Accept", no: "Decline", close: "Close without accepting",
    label: "Cookie consent", link: "Cookies"
  };

  const read = () => {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) || "null");
      if (!saved || (saved.v !== "yes" && saved.v !== "no")) return null;
      if (saved.v === "no" && Date.now() - saved.at > ASK_AGAIN_DAYS * 864e5) return null;
      return saved.v;
    } catch { return null; }
  };
  const write = v => { try { localStorage.setItem(KEY, JSON.stringify({ v, at: Date.now() })); } catch { /* navigazione privata: si chiede di nuovo */ } };

  let loaded = false;
  const loadTag = () => {
    if (loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    gtag("consent", "default", { ad_storage: "granted", ad_user_data: "granted", ad_personalization: "denied", analytics_storage: "denied" });
    gtag("js", new Date());
    gtag("config", ADS_ID);
    const s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(ADS_ID);
    document.head.appendChild(s);
  };

  // Un clic sul pulsante di download conta come conversione, solo con il tag caricato.
  document.addEventListener("click", event => {
    const link = event.target.closest?.("[data-release-download]");
    if (!link || !loaded || !CONVERSION_LABEL) return;
    gtag("event", "conversion", { send_to: ADS_ID + "/" + CONVERSION_LABEL, transport_type: "beacon" });
  });

  const dropCookies = () => {
    document.cookie.split(";").map(c => c.split("=")[0].trim()).filter(n => /^_(gcl|ga|gid)/.test(n)).forEach(n => {
      document.cookie = n + "=; Max-Age=0; path=/";
      document.cookie = n + "=; Max-Age=0; path=/; domain=." + location.hostname;
    });
  };

  const style = () => {
    if (document.getElementById("consent-style")) return;
    const css = document.createElement("style");
    css.id = "consent-style";
    css.textContent = `
.consent{position:fixed;z-index:50;left:var(--gutter);right:var(--gutter);bottom:var(--s4);max-width:640px;margin-inline:auto;
  background:var(--surface);color:var(--ink);border:1px solid var(--line-strong);border-radius:var(--r-pan);box-shadow:var(--shadow);
  padding:var(--s4) var(--s5);font:var(--fs-s)/1.5 var(--font)}
.consent p{margin:0 var(--s6) var(--s3) 0}
.consent a{color:var(--accent)}
.consent .row{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2) var(--s3)}
.consent .row a{margin-right:auto}
.consent button{min-height:40px;padding:0 var(--s4);border-radius:var(--r-ctl);font:600 var(--fs-s) var(--font);cursor:pointer;
  border:1px solid var(--accent);background:var(--surface);color:var(--accent)}
.consent button[data-v=yes]{background:var(--accent);color:var(--on-accent)}
.consent .x{position:absolute;top:var(--s2);right:var(--s2);min-height:0;width:32px;height:32px;padding:0;border:0;font-size:1.25rem;line-height:1;color:var(--muted)}
.consent button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}`;
    document.head.appendChild(css);
  };

  const banner = () => {
    if (document.querySelector(".consent")) return;
    style();
    const box = document.createElement("div");
    box.className = "consent";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", t.label);
    const p = document.createElement("p");
    p.textContent = t.text;
    const row = document.createElement("div");
    row.className = "row";
    const more = document.createElement("a");
    more.href = privacy;
    more.textContent = t.more;
    const button = (v, text, cls) => {
      const b = document.createElement("button");
      b.type = "button"; b.dataset.v = v; b.textContent = text;
      if (cls) { b.className = cls; b.setAttribute("aria-label", t.close); }
      return b;
    };
    // Rifiuta e Accetta hanno lo stesso peso; chiudere con la X vale come rifiuto.
    row.append(more, button("no", t.no), button("yes", t.yes));
    box.append(button("no", "×", "x"), p, row);
    box.addEventListener("click", event => {
      const v = event.target.closest("button")?.dataset.v;
      if (!v) return;
      write(v);
      box.remove();
      if (v === "yes") loadTag();
      else { dropCookies(); if (loaded) location.reload(); }
    });
    document.body.appendChild(box);
  };

  // Link "Cookie" nel piè di pagina per cambiare scelta in ogni momento.
  const nav = document.querySelector("footer nav");
  if (nav) {
    const a = document.createElement("a");
    a.href = "#cookie";
    a.textContent = t.link;
    a.addEventListener("click", event => { event.preventDefault(); banner(); });
    nav.appendChild(a);
  }

  const choice = read();
  if (choice === "yes") loadTag();
  else if (choice !== "no") banner();
})();
