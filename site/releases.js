/* Enhance the verified static download; published beta releases are eligible. */
(() => {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 5000);
  const safeURL = (value, host) => {
    try { const url = new URL(value); return url.protocol === "https:" && url.hostname === host && url.pathname.startsWith("/realfulvio/Trama/"); }
    catch { return false; }
  };
  const versionCore = version => version.replace(/^v/, "").split(/[+-]/, 1)[0].split(".").map(Number);
  const staticTag = document.querySelector("[data-release-download]")?.getAttribute("href")
    ?.match(/\/releases\/download\/(v?\d+\.\d+\.\d+)/)?.[1];
  const minimum = staticTag ? versionCore(staticTag) : null;
  const stableOnly = document.documentElement.dataset.releaseChannel === "stable";
  fetch("https://api.github.com/repos/realfulvio/Trama/releases?per_page=30", {
    signal: controller.signal, credentials: "omit", referrerPolicy: "no-referrer",
    headers: { Accept: "application/vnd.github+json" }
  }).then(response => { if (!response.ok) throw new Error("Release lookup unavailable"); return response.json(); })
    .then(releases => {
      if (!Array.isArray(releases)) return;
      const published = releases.filter(release => !release.draft && (!stableOnly || release.prerelease === false) &&
        /^v?\d+\.\d+\.\d+(?:[-+][a-zA-Z0-9.-]+)?$/.test(release.tag_name || "") &&
        Number.isFinite(Date.parse(release.published_at)) && safeURL(release.html_url, "github.com"))
        .sort((a, b) => Date.parse(b.published_at) - Date.parse(a.published_at));
      for (const release of published) {
        const version = release.tag_name.replace(/^v/, "");
        // Cached API results can lag behind the deployed static download.
        if (minimum) {
          const candidate = versionCore(version);
          const firstDifference = candidate.findIndex((value, index) => value !== minimum[index]);
          if (firstDifference >= 0 && candidate[firstDifference] < minimum[firstDifference]) continue;
        }
        const assets = Array.isArray(release.assets) ? release.assets : [];
        const downloadLinks = [...document.querySelectorAll("[data-release-download]")];
        const urls = downloadLinks.map(node => {
          const suffix = node.dataset.releaseDownload === "installer" ? "-Setup.exe" : ".zip";
          return assets.find(item => item.name === `Trama-${version}-Windows-x64${suffix}` &&
            safeURL(item.browser_download_url, "github.com"))?.browser_download_url;
        });
        if (!urls.length || urls.some(url => !url)) continue;
        document.querySelectorAll("[data-release-version]").forEach(node => { node.textContent = `${release.prerelease ? "Beta " : ""}${version}`; });
        downloadLinks.forEach((node, index) => { node.href = urls[index]; });
        document.querySelectorAll("[data-release-page]").forEach(node => { node.href = release.html_url; node.textContent = `${document.documentElement.lang.startsWith("it") ? "Novità" : "What\'s new in"} ${version}`; });
        break;
      }
    }).catch(() => { /* Keep the working static version and links on network/rate-limit errors. */ })
    .finally(() => clearTimeout(timer));
})();
