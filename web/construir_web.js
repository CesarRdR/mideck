// Fabrica la web estatica (docs/) a partir de web/plantilla.html.
// Escribe docs/index.html (espanol), docs/en/index.html (ingles), las guias (web/guias.js), docs/sitemap.xml y docs/compartir.jpg.
// Asi Google ve todos los textos sin tener que ejecutar JavaScript.
// Uso: node web/construir_web.js   (necesita Node y Playwright)
const fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const { construirGuias, listaPortada } = require("./construir_guias.js");

const RAIZ = path.join(__dirname, "..");
const DOCS = path.join(RAIZ, "docs");
const PLANTILLA = fs.readFileSync(path.join(__dirname, "plantilla.html"), "utf8");
const WEB = "https://cesarrdr.github.io/mideck/";
const ORIGEN = "https://mideck.local/";
const IDIOMAS = [{ lang: "es", ruta: "", archivo: "index.html" }, { lang: "en", ruta: "en/", archivo: "en/index.html" }];

(async () => {
  const navegador = await chromium.launch();
  const page = await navegador.newPage({ viewport: { width: 1280, height: 800 } });
  // la "web" se sirve desde la carpeta docs, y las dos paginas desde la plantilla
  await page.route("**/*", async route => {
    const url = route.request().url();
    if (!url.startsWith(ORIGEN)) return /fonts\.(googleapis|gstatic)\.com/.test(url) ? route.continue() : route.abort();
    let rel = decodeURIComponent(new URL(url).pathname.slice(1));
    if (rel === "" || rel === "en/") return route.fulfill({ body: PLANTILLA, contentType: "text/html; charset=utf-8" });
    const f = path.join(DOCS, rel);
    if (fs.existsSync(f) && fs.statSync(f).isFile()) return route.fulfill({ path: f });
    return route.fulfill({ status: 404, body: "" });
  });

  for (const { lang, ruta, archivo } of IDIOMAS) {
    await page.addInitScript(([l, g]) => { window.__MIDECK_LANG = l; window.__MIDECK_GUIAS = g; }, [lang, listaPortada(lang)]);
    await page.goto(ORIGEN + ruta, { waitUntil: "networkidle" });
    const html = await page.evaluate(l => {
      document.documentElement.lang = l;
      const fr = document.querySelector("#vid iframe");
      fr.removeAttribute("style");
      return "<!DOCTYPE html>\n" + document.documentElement.outerHTML + "\n";
    }, lang);
    fs.mkdirSync(path.dirname(path.join(DOCS, archivo)), { recursive: true });
    fs.writeFileSync(path.join(DOCS, archivo), html);
    console.log("escrito docs/" + archivo);
    if (lang === "es") {
      // imagen que sale al compartir el enlace (1200x630): la portada tal cual
      await page.setViewportSize({ width: 1200, height: 630 });
      await page.addStyleTag({ content: ".hero .acc,.hero .fine,.chipvivo{display:none!important}.hero .wrap{align-items:center}" });
      await page.waitForTimeout(1500);
      await page.screenshot({ path: path.join(DOCS, "compartir.jpg"), type: "jpeg", quality: 85 });
      await page.setViewportSize({ width: 1280, height: 800 });
      console.log("escrito docs/compartir.jpg");
    }
  }
  await navegador.close();

  // paginas de guias (docs/guias/ y docs/en/guides/)
  const guias = construirGuias();

  const hoy = new Date().toISOString().slice(0, 10);
  const alt = IDIOMAS.map(i => `    <xhtml:link rel="alternate" hreflang="${i.lang}" href="${WEB}${i.ruta}"/>`).join("\n");
  const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
${IDIOMAS.map(i => `  <url>\n    <loc>${WEB}${i.ruta}</loc>\n    <lastmod>${hoy}</lastmod>\n${alt}\n  </url>`).join("\n")}
${guias.map(g => `  <url>\n    <loc>${g.url}</loc>\n    <lastmod>${g.fecha}</lastmod>\n    <xhtml:link rel="alternate" hreflang="es" href="${g.es}"/>\n    <xhtml:link rel="alternate" hreflang="en" href="${g.en}"/>\n  </url>`).join("\n")}
</urlset>
`;
  fs.writeFileSync(path.join(DOCS, "sitemap.xml"), sitemap);
  console.log("escrito docs/sitemap.xml");
})();
