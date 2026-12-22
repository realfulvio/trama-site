"""Genera le pagine Novità (novita/ e en/whats-new/) dalle note di rilascio di Trama.

Uso: python tools/novita.py PERCORSO_DEL_CLONE_DI_TRAMA
Legge docs/release-*.md dalla 0.104 in poi: la parte prima di "## English" è
l'italiano, quella dopo l'inglese. Solo libreria standard.

Regola del sito: niente nomi né estensioni di formati di prodotti di terzi.
Le voci che li contengono vengono saltate e il generatore le elenca a video.
"""
from datetime import date
import html
import json
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen

CURVES = '<svg class="hero-bg" viewBox="0 0 1440 640" preserveAspectRatio="none" aria-hidden="true"><path pathLength="1" d="M-20 560C420 560 520 150 1460 110"/><path pathLength="1" d="M-20 600C560 600 700 260 1460 220"/><path pathLength="1" d="M-20 500C300 500 420 60 1460 40"/></svg>'
DOWNLOAD_MARK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v11M7 11l5 5 5-5M5 20h14"/></svg>'
WINDOWS_MARK = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="2" y="2" width="9.5" height="9.5" rx=".6"/><rect x="12.5" y="2" width="9.5" height="9.5" rx=".6"/><rect x="2" y="12.5" width="9.5" height="9.5" rx=".6"/><rect x="12.5" y="12.5" width="9.5" height="9.5" rx=".6"/></svg>'
USB_MARK = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M8.8 1.8h6.4a.8.8 0 0 1 .8.8v5H8v-5a.8.8 0 0 1 .8-.8zm1 1.8v1.6h1.6V3.6zm2.8 0v1.6h1.6V3.6z"/><path fill-rule="evenodd" d="M8.4 7.6h7.2a2.4 2.4 0 0 1 2.4 2.4v9.8a2.4 2.4 0 0 1-2.4 2.4H8.4A2.4 2.4 0 0 1 6 19.8V10a2.4 2.4 0 0 1 2.4-2.4zM12 14.9a1.6 1.6 0 1 0 0 3.2 1.6 1.6 0 0 0 0-3.2z"/></svg>'
GITHUB_MARK = '<svg viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8z"/></svg>'


def download_row(code, installer_url, zip_url):
    """Pulsanti di scarico come nella home: icona, nome e dettaglio piccolo; nome completo in aria-label."""
    if code == "it":
        items = (("Scarica l’installer per Windows x64", "Installer", "Windows x64 · .exe"),
                 ("Scarica la versione portabile per Windows x64 (ZIP)", "Portabile", "Windows x64 · .zip"),
                 ("Codice sorgente su GitHub", "Codice", "su GitHub"))
    else:
        items = (("Download the Windows x64 installer", "Installer", "Windows x64 · .exe"),
                 ("Download the portable version for Windows x64 (ZIP)", "Portable", "Windows x64 · .zip"),
                 ("Source code on GitHub", "Code", "on GitHub"))
    (ia, il, isub), (pa, pl, psub), (ga, gl, gsub) = items
    return (f'<div class="dl-row"><a class="dl" data-release-download="installer" href="{installer_url}" aria-label="{ia}" title="{ia}">{WINDOWS_MARK}<span><b>{il}</b><small>{isub}</small></span></a>'
            f'<a class="dl alt" data-release-download="portable" href="{zip_url}" aria-label="{pa}" title="{pa}">{USB_MARK}<span><b>{pl}</b><small>{psub}</small></span></a>'
            f'<a class="dl alt" href="https://github.com/realfulvio/Trama" aria-label="{ga}" title="{ga}">{GITHUB_MARK}<span><b>{gl}</b><small>{gsub}</small></span></a></div>')
SITE = Path(__file__).resolve().parent.parent
FIRST = (0, 104, 0)
RECENT_RELEASES = 10
THIRD_PARTY = re.compile(r"\bPZ[A-Z]\b|Prism|GraphPad|\.pz", re.I)

TEXT = {
    "it": {
        "path": "novita/index.html", "url": "https://tramastat.org/novita/", "alt": "https://tramastat.org/en/whats-new/",
        "title": "Novità di Trama: ultime versioni e cambiamenti",
        "desc": "Analisi statistiche, fogli di lavoro, grafici e correzioni nelle ultime dieci versioni di Trama, il software di statistica per Windows.",
        "skip": "Vai al contenuto", "lang": "Lingua", "nav": "Pagine",
        "h1": "Novità", "lead": "Che cosa è cambiato nelle ultime dieci versioni di Trama.",
        "latest": "Ultima versione", "notes": "Note di rilascio e download", "all": "Tutte le versioni su GitHub",
        "download": "Scarica",
        "dl_long": "Scarica la {v}", "jump": "Vai a una versione", "close_h": "Scarica Trama", "close_p": "Installer e ZIP portabile per Windows 10 e 11 a 64 bit.", "dl_win": "Scarica per Windows x64", "code": "Codice su GitHub",
    },
    "en": {
        "path": "en/whats-new/index.html", "url": "https://tramastat.org/en/whats-new/", "alt": "https://tramastat.org/novita/",
        "title": "What’s new in Trama: latest releases and changes",
        "desc": "Statistical analyses, worksheets, graphs and fixes in the ten most recent releases of Trama, the free statistics software for Windows.",
        "skip": "Skip to content", "lang": "Language", "nav": "Pages",
        "h1": "What’s new", "lead": "Changes in the ten most recent Trama releases.",
        "latest": "Latest version", "notes": "Release notes and download", "all": "All versions on GitHub",
        "download": "Download",
        "dl_long": "Download {v}", "jump": "Jump to a version", "close_h": "Download Trama", "close_p": "Installer and portable ZIP for 64-bit Windows 10 and 11.", "dl_win": "Download for Windows x64", "code": "Code on GitHub",
    },
}


def inline(md, version):
    out = html.escape(md.replace("….", "…"), quote=False)
    def link(match):
        label, target = match.groups()
        if re.fullmatch(r"[a-zA-Z0-9._-]+\.md", target):
            return f'<a href="https://github.com/realfulvio/Trama/blob/v{version}/docs/{target}">{label}</a>'
        if re.fullmatch(r"examples/[a-zA-Z0-9_-]+\.alab", target):
            return f'<a href="https://raw.githubusercontent.com/realfulvio/Trama/v{version}/docs/{target}">{label}</a>'
        return label
    out = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return out


def bullets(block):
    items, cur = [], None
    for line in block.splitlines():
        if line.startswith("- "):
            cur = [line[2:].strip()]
            items.append(cur)
        elif cur is not None and line.startswith("  ") and line.strip():
            cur.append(line.strip())
        else:
            cur = None
    if not items:  # alcune note inglesi sono un riassunto in prosa: ogni paragrafo diventa una voce
        paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", block)]
        return [p for p in paras if p and not p.startswith(("#", "Extract the ZIP", "Estrai lo ZIP")) and not p.lower().startswith("summary")]
    # Le novità dei comandi possono precedere l'elenco delle analisi.
    lead = re.split(r"^- ", block, maxsplit=1, flags=re.M)[0]
    intro = [" ".join(p.split()) for p in re.split(r"\n\s*\n", lead)
             if "**" in p and not p.lstrip().startswith("#")]
    return intro + [" ".join(i) for i in items]


def published_releases():
    releases = {}
    url = "https://api.github.com/repos/realfulvio/Trama/releases?per_page=100"
    while url:
        request = Request(url, headers={"User-Agent": "trama-site", "Accept": "application/vnd.github+json"})
        with urlopen(request, timeout=30) as response:
            data = json.load(response)
            next_page = re.search(r'<([^>]+)>; rel="next"', response.headers.get("Link", ""))
        for item in data:
            tag = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", item["tag_name"])
            if tag and not item["draft"] and item["published_at"]:
                version = tuple(map(int, tag.groups()))
                if version >= FIRST:
                    releases[version] = item
        url = next_page[1] if next_page else None
    return releases


def releases(trama, published):
    notes = {}
    for f in sorted((Path(trama) / "docs").glob("release-*.md")):
        text = f.read_text(encoding="utf-8")
        m = re.match(r"# Trama (\d+)\.(\d+)\.(\d+)", text)
        if m:
            notes[tuple(map(int, m.groups()))] = text

    recent = sorted(published, key=lambda v: (published[v]["published_at"], v), reverse=True)[:RECENT_RELEASES]
    if not recent:
        sys.exit("Nessuna versione di Trama pubblicata.")
    found = []
    for ver in recent:
        text = notes.get(ver, published[ver]["body"] or "")
        it, _, en = text.partition("\n## English")
        en = en.split("\n", 1)[1] if "\n" in en else ""
        en = re.split(r"^## (?:Collaudo|Validation)\s*$", en, maxsplit=1, flags=re.M)[0]
        lang = {"it": bullets(it), "en": bullets(en)}
        for code, items in lang.items():
            kept = [i for i in items if not THIRD_PARTY.search(i)]
            for i in items:
                if THIRD_PARTY.search(i):
                    print(f"saltata ({code} {'.'.join(map(str, ver))}): {i[:70]}…")
            lang[code] = kept
        found.append((ver, lang, published[ver]["prerelease"]))
    return found


def windows_downloads(version):
    base = f"{RELEASE_ROOT}/download/v{version}/Trama-{version}-Windows-x64"
    return base + "-Setup.exe", base + ".zip"


def has_windows_downloads(version, release):
    urls = {asset["browser_download_url"] for asset in release["assets"] if asset["state"] == "uploaded"}
    return set(windows_downloads(version)) <= urls


def download_release(published):
    """Choose the newest published version with both Windows downloads."""
    for version, release in sorted(published.items(), reverse=True):
        label = ".".join(map(str, version))
        if has_windows_downloads(label, release):
            return label, release["prerelease"]
    raise ValueError("Nessuna versione con installer e portabile disponibili.")


def page(code, rels, download):
    t = TEXT[code]
    up = "../../" if code == "en" else "../"
    home = up + ("en/" if code == "en" else "")
    feats = up + ("en/features/" if code == "en" else "funzionalita/")
    other = up + ("novita/" if code == "en" else "en/whats-new/")
    names = {"it": ("Home", "Funzionalità", "Novità"), "en": ("Home", "Features", "What’s new")}[code]
    gh_label = "Codice sorgente su GitHub" if code == "it" else "Source code on GitHub"
    version, beta = download
    channel = "beta" if beta else "stable"
    installer_url, zip_url = windows_downloads(version)
    dl_row = download_row(code, installer_url, zip_url)
    arts = []
    for i, (ver, lang, prerelease) in enumerate(rels):
        v = ".".join(map(str, ver))
        title = f"{v} beta" if prerelease else v
        badge = f' <span class="tag">{t["latest"]}</span>' if i == 0 else ""
        lis = "".join(f"<li>{inline(x, v)}</li>" for x in lang[code])
        details = f"<ul>{lis}</ul>" if lis else ""
        arts.append(
            f'<article class="rel rv{" latest" if i == 0 else ""}" id="v{v.replace(".", "-")}">'
            f'<h2>Trama {title}{badge}</h2>{details}'
            f'<a href="https://github.com/realfulvio/Trama/releases/tag/v{v}">{t["notes"]}</a></article>'
        )
    vers = "".join(f'<li><a href="#v{".".join(map(str, ver)).replace(".", "-")}">{".".join(map(str, ver))}</a></li>' for ver, _, _ in rels)
    langs = (
        f'<span class="on" aria-current="true" lang="it" title="Italiano">IT</span><a href="{other}" hreflang="en" lang="en" title="English" aria-label="English">EN</a>'
        if code == "it" else
        f'<a href="{other}" hreflang="it" lang="it" title="Italiano" aria-label="Italiano">IT</a><span class="on" aria-current="true" lang="en" title="English">EN</span>'
    )
    it_url, en_url = TEXT["it"]["url"], TEXT["en"]["url"]
    homepage = SITE / ("en/index.html" if code == "en" else "index.html")
    picture = re.search(r'<meta property="og:image" content="https://tramastat\.org/([^"]+)">',
                        homepage.read_text(encoding="utf-8"))
    if picture is None or not (SITE / picture[1]).is_file():
        raise ValueError(f"{homepage}: social preview image missing")
    social_url = "https://tramastat.org/" + html.escape(picture[1], quote=True)
    return f"""<!doctype html>
<html lang="{code}" data-release-channel="{channel}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t["title"]}</title>
<meta name="description" content="{t["desc"]}">
<link rel="canonical" href="{t["url"]}">
<link rel="alternate" hreflang="it" href="{it_url}">
<link rel="alternate" hreflang="en" href="{en_url}">
<link rel="alternate" hreflang="x-default" href="{en_url}">
<link rel="icon" type="image/svg+xml" href="{up}site/trama.svg">
<link rel="preload" href="{up}site/fonts/bricolage-grotesque-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}site/style.css">
<link rel="stylesheet" href="{up}site/pages.css">
<meta property="og:site_name" content="Trama">
<meta property="og:type" content="website">
<meta property="og:url" content="{t["url"]}">
<meta property="og:title" content="{t["title"]}">
<meta property="og:description" content="{t["desc"]}">
<meta property="og:image" content="{social_url}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#08232f">
</head>
<body>
<a class="skip" href="#contenuto">{t["skip"]}</a>
<header class="top"><div class="wrap">
<a class="brand" href="{home}"><img src="{up}site/trama.svg" alt="" width="34" height="34">Trama</a>
<nav aria-label="{t["nav"]}"><a href="{home}">{names[0]}</a><a href="{feats}">{names[1]}</a><a href="./" aria-current="page">{names[2]}</a></nav>
<div class="langs" role="group" aria-label="{t["lang"]}">{langs}</div>
<a class="gh" href="https://github.com/realfulvio/Trama" aria-label="{gh_label}" title="{gh_label}">{GITHUB_MARK}<span>GitHub</span></a>
<a class="btn" data-release-download="installer" href="{installer_url}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v11M7 11l5 5 5-5M5 20h14"/></svg>{t["download"]}</a></div></header>
<main id="contenuto">
<div class="phead">{CURVES}<div class="wrap page-in"><h1>{t["h1"]}</h1><p>{t["lead"]}</p>
{dl_row}
<ul class="vers" aria-label="{t["jump"]}">{vers}</ul></div></div>
<div class="wrap page-body"><div class="tl">
{chr(10).join(arts)}
</div>
<p class="tl-end"><a href="https://github.com/realfulvio/Trama/releases">{t["all"]}</a></p>
<div class="close rv"><div><h2>{t["close_h"]}</h2><p>{t["close_p"]}</p></div>{dl_row}</div></div>
</main>
<footer><div class="wrap"><div class="brand"><img src="{up}site/trama.svg" alt="" width="34" height="34">Trama</div><nav aria-label="{t["nav"]}"><a href="{home}">{names[0]}</a><a href="{feats}">{names[1]}</a><a href="./">{names[2]}</a><a class="gh-foot" href="https://github.com/realfulvio/Trama">{GITHUB_MARK}GitHub</a><a href="https://github.com/realfulvio/Trama/blob/main/LICENSE">{"Licenza MIT" if code == "it" else "MIT licence"}</a><a href="../privacy/" data-privacy>Privacy</a></nav></div></footer>
<script src="{up}site/motion.js" defer></script>
<script src="{up}site/releases.js" defer></script>
</body>
</html>
"""


VERSION = r"\d+\.\d+\.\d+"
RELEASE_ROOT = "https://github.com/realfulvio/Trama/releases"


def refresh_release_fields(download, catalogue):
    """Update static downloads and the catalogue release labels, including without JavaScript."""
    version, beta = download
    channel = "beta" if beta else "stable"
    catalogue_version = ".".join(map(str, catalogue[0]))
    catalogue_title = f"{catalogue_version} beta" if catalogue[2] else catalogue_version
    feature_pages = {"index.html": "funzionalita/index.html", "en/index.html": "en/features/index.html"}
    for name in ("index.html", "en/index.html", "funzionalita/index.html", "en/features/index.html",
                 "privacy/index.html", "en/privacy/index.html"):
        path = SITE / name
        text = path.read_text(encoding="utf-8")
        text = re.sub(r'(<html lang="(?:it|en)")(?: data-release-channel="[^"]+")?(>)',
                      rf'\g<1> data-release-channel="{channel}"\2', text)
        text = re.sub(rf"{RELEASE_ROOT}/download/v{VERSION}/Trama-{VERSION}-Windows-x64\.zip",
                      f"{RELEASE_ROOT}/download/v{version}/Trama-{version}-Windows-x64.zip", text)
        text = re.sub(rf"{RELEASE_ROOT}/download/v{VERSION}/Trama-{VERSION}-Windows-x64-Setup\.exe",
                      f"{RELEASE_ROOT}/download/v{version}/Trama-{version}-Windows-x64-Setup.exe", text)
        if name in feature_pages:
            label = f"Beta {version}" if beta else version
            text = re.sub(rf"{RELEASE_ROOT}/tag/v{VERSION}", f"{RELEASE_ROOT}/tag/v{version}", text)
            text = re.sub(rf'("softwareVersion":"){VERSION}(")', rf'\g<1>{version}\2', text)
            text = re.sub(rf'(data-release-version>)(?:Beta )?{VERSION}', rf'\g<1>{label}', text)
            text = re.sub(rf'Trama-{VERSION}-Windows-x64\.zip', f'Trama-{version}-Windows-x64.zip', text)
            count = (SITE / feature_pages[name]).read_text(encoding="utf-8").count('data-s="ok"')
            text = re.sub(r'<b data-map-count data-n="\d+">\d+</b>', f'<b data-map-count data-n="{count}">{count}</b>', text)
        elif name in ("funzionalita/index.html", "en/features/index.html"):
            text = re.sub(rf"((?:Trama |nella |in the )){VERSION}(?: beta)?", rf"\g<1>{catalogue_title}", text)
            text = re.sub(rf"{RELEASE_ROOT}/tag/v{VERSION}", f"{RELEASE_ROOT}/tag/v{catalogue_version}", text)
            text = re.sub(rf"((?:Novità |What's new in )){VERSION}(</a>)", rf"\g<1>{catalogue_version}\2", text)
            text = text.replace(" data-release-page", "")
            for status in ("ok", "plan"):
                count = text.count(f'data-s="{status}"')
                text = re.sub(rf'(data-feature-count="{status}">)\d+', rf'\g<1>{count}', text)
        path.write_text(text, encoding="utf-8")


def refresh_sitemap():
    path = SITE / "sitemap.xml"
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"<lastmod>\d{4}-\d{2}-\d{2}</lastmod>", f"<lastmod>{date.today()}</lastmod>", text)
    path.write_text(text, encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    published = published_releases()
    rels = releases(sys.argv[1], published)
    download = download_release(published)
    for code in ("it", "en"):
        out = SITE / TEXT[code]["path"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(code, rels, download), encoding="utf-8")
        print("scritto", out.relative_to(SITE), len(rels), "versioni")
    refresh_release_fields(download, rels[0])
    refresh_sitemap()


if __name__ == "__main__":
    main()
