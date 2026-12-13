// Fabrica las paginas de guias a partir de web/guias.js.
// Escribe docs/guias/... (espanol) y docs/en/guides/... (ingles).
// Lo llama construir_web.js; tambien se puede usar solo:  node web/construir_guias.js
const fs = require("fs"), path = require("path");

const GUIAS = require("./guias.js");
const DOCS = path.join(__dirname, "..", "docs");
const WEB = "https://cesarrdr.github.io/mideck/";
const DESCARGA = "https://github.com/CesarRdR/mideck/releases/latest/download/MiDeck-Setup.exe";
const GOATCOUNTER = "https://cesarrdr.goatcounter.com/count";
// Amazon Afiliados (etiqueta mideck-21): busquedas en amazon.es. Mismas URLs que ENLACES en web/plantilla.html
const AMAZON = {
  soporte: { url: "https://www.amazon.es/s?k=soporte+tablet+escritorio&tag=mideck-21", icono: '<path d="M6 20h12M12 20v-5M7 4h10l-2 11H9z"/>',
    es: ["Soporte para tablet", "Para tenerla de pie junto al monitor"], en: ["Tablet stand", "To keep it upright next to your monitor"] },
  cable: { url: "https://www.amazon.es/s?k=cable+usb+c+datos+2m&tag=mideck-21", icono: '<path d="M4 20v-6a4 4 0 0 1 4-4h8a4 4 0 0 0 4-4V3M8 20h-2M20 3h-2"/>',
    es: ["Cable USB‑C de datos (2 m)", "Que pase datos, no solo carga, y llegue a la torre"], en: ["USB‑C data cable (2 m)", "Carries data, not just power, and reaches your tower"] },
  tablet: { url: "https://www.amazon.es/s?k=tablet+android+10+pulgadas&tag=mideck-21", icono: '<rect x="4.5" y="2.5" width="15" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    es: ["Tablet Android económica", "Si no tienes ninguna, con 10\" basta"], en: ["Budget Android tablet", "If you don't have one, 10\" is plenty"] }
};

const L = {
  es: { carpeta: "guias/", inicio: WEB, otro: "en", nav: "Guías", todas: "Todas las guías",
        indiceTitulo: "Guías de MiDeck: tu tablet Android como panel de control del PC",
        indiceH1: "Guías", indiceDesc: "Guías para convertir tu tablet o móvil Android en el panel de control de tu PC: Stream Deck gratis, depuración USB, ideas para tablets viejas y más.",
        indiceIntro: "Todo lo que necesitas para convertir una tablet o un móvil Android en el panel de control de tu PC, explicado paso a paso.",
        ctaH: "Prueba MiDeck gratis", ctaP: "Convierte tu tablet Android en el panel de tu PC. Por cable USB, sin anuncios y sin instalar nada en la tablet. Para Windows 10 y 11.",
        compH: "Lo que te puede hacer falta", compVer: "Ver en Amazon", compAviso: "Enlaces de afiliado: si compras, me llevo una pequeña comisión y a ti no te cuesta más. Como Afiliado de Amazon, obtengo ingresos por las compras adscritas que cumplen los requisitos aplicables.",
        ctaBtn: "Descargar para Windows", ctaVer: "Ver cómo es", faq: "Preguntas frecuentes", mas: "Más guías", leer: "Leer guía",
        act: "Actualizado", locale: "es_ES",
        marcas: "Stream Deck, Spotify, Discord, WhatsApp y Google Calendar son marcas de sus dueños. MiDeck no está afiliado a ellos." },
  en: { carpeta: "en/guides/", inicio: WEB + "en/", otro: "es", nav: "Guides", todas: "All guides",
        indiceTitulo: "MiDeck guides: your Android tablet as a PC control panel",
        indiceH1: "Guides", indiceDesc: "Guides to turn your Android tablet or phone into a control panel for your PC: free Stream Deck, USB debugging, ideas for old tablets and more.",
        indiceIntro: "Everything you need to turn an Android tablet or phone into your PC's control panel, explained step by step.",
        ctaH: "Try MiDeck for free", ctaP: "Turn your Android tablet into your PC's control panel. Over USB, no ads and nothing to install on the tablet. For Windows 10 and 11.",
        compH: "What you might need", compVer: "See on Amazon", compAviso: "Affiliate links (Amazon Spain): if you buy, I get a small commission at no extra cost to you. As an Amazon Associate I earn from qualifying purchases.",
        ctaBtn: "Download for Windows", ctaVer: "See what it looks like", faq: "FAQ", mas: "More guides", leer: "Read guide",
        act: "Updated", locale: "en_US",
        marcas: "Stream Deck, Spotify, Discord, WhatsApp and Google Calendar are trademarks of their owners. MiDeck is not affiliated with them." }
};

const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const urlGuia = (lang, g) => WEB + L[lang].carpeta + g[lang].slug + "/";
const urlIndice = lang => WEB + L[lang].carpeta;
const enlazar = (html, lang) => html
  .replace(/\{WEB\}/g, L[lang].inicio)
  .replace(/\{GUIA:([\w-]+)\}/g, (_, id) => { const g = GUIAS.find(x => x.id === id); if (!g) throw new Error("guia no existe: " + id); return urlGuia(lang, g); });

const ICONO = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Crect x='1' y='1' width='10' height='10' rx='3' fill='%23ececef'/%3E%3Crect x='13' y='1' width='10' height='10' rx='3' fill='%23ececef'/%3E%3Crect x='1' y='13' width='10' height='10' rx='3' fill='%23ececef'/%3E%3Crect x='13' y='13' width='10' height='10' rx='3' fill='%232fbf7a'/%3E%3C/svg%3E";

const CSS = `
:root{color-scheme:light dark;--bg:light-dark(#f4f3ef,#0e0f12);--card:light-dark(#ffffff,#16181c);--ink:light-dark(#16171b,#ececef);
--sub:light-dark(#5d616b,#9a9ea7);--line:light-dark(#e2e0da,#26292e);--ac:#2fbf7a;--ac-ink:#06281a;--dark:#0b0c0e}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.7 Figtree,system-ui,sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit}
.top{background:var(--dark);color:#ececef;padding:16px max(5vw,18px)}
.top .in{max-width:1080px;margin:0 auto;display:flex;align-items:center;gap:1.2rem}
.logo{display:flex;align-items:center;gap:.6rem;font-weight:800;font-size:20px;letter-spacing:-.02em;text-decoration:none}
.logo i{display:grid;grid-template-columns:repeat(2,9px);gap:3px}.logo i b{width:9px;height:9px;border-radius:2.5px;background:#ececef}.logo i b:last-child{background:var(--ac)}
.top nav{margin-left:auto;display:flex;gap:1rem;align-items:center;font-size:15px}.top nav a{text-decoration:none;opacity:.8}.top nav a:hover{opacity:1}
.lang{border:1px solid #3a3d44;border-radius:999px;padding:5px 11px;font-weight:600;font-size:13px}
.hero{background:var(--dark);color:#ececef;padding:clamp(28px,5vw,60px) max(5vw,18px) clamp(36px,5vw,64px)}
.hero .in,.main .in{max-width:760px;margin:0 auto}
.migas{font-size:14px;color:#9a9ea7;margin-bottom:14px}.migas a{text-decoration:none}.migas a:hover{text-decoration:underline}
h1,h2,h3{line-height:1.12;letter-spacing:-.02em;text-wrap:balance}
h1{font-size:clamp(32px,4.6vw,48px);font-weight:800;margin:0}
.hero p{color:#a7abb4;font-size:clamp(17px,1.6vw,19px);margin:18px 0 0}
.fecha{font-size:14px;color:#7d828b;margin-top:16px}
.main{padding:clamp(24px,4vw,48px) max(5vw,18px) 40px}
.main h2{font-size:clamp(24px,2.6vw,30px);font-weight:800;margin:44px 0 12px}
.main h3{font-size:20px;margin:28px 0 8px}
.main p,.main li{color:var(--ink)}
.main ul,.main ol{padding-left:1.3em}.main li{margin:6px 0}
.main li::marker{color:var(--ac);font-weight:700}
.main a{color:light-dark(#16804f,#5ad59a);text-underline-offset:3px}
.tabla{overflow-x:auto;margin:18px 0;border:1px solid var(--line);border-radius:14px;background:var(--card)}
table{border-collapse:collapse;width:100%;font-size:15.5px;line-height:1.5}
th,td{text-align:left;padding:12px 14px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-weight:700;background:color-mix(in srgb,var(--ac) 10%,transparent)}tr:last-child td{border-bottom:0}
.cta{margin:46px 0 10px;background:var(--dark);color:#ececef;border-radius:22px;padding:clamp(24px,4vw,38px)}
.cta h2{margin:0 0 8px;color:#fff}.cta p{color:#a7abb4;margin:0 0 20px}
.btns{display:flex;flex-wrap:wrap;gap:.8rem}
.btn{display:inline-flex;align-items:center;gap:.55rem;min-height:48px;padding:0 1.3rem;border-radius:12px;font:600 16px Figtree,sans-serif;text-decoration:none!important}
.btn.pri{background:var(--ac);color:var(--ac-ink)!important}.btn.sec{border:1px solid #6b6f78;color:#ececef!important}
.btn svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
details{border-bottom:1px solid var(--line);padding:14px 0}
summary{font-weight:700;font-size:18px;cursor:pointer}
details p{color:var(--sub);margin:8px 0 0}
.main .lista{display:grid;gap:12px;margin-top:18px;padding:0;list-style:none}
.lista li{margin:0}
.lista a{display:block;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px;text-decoration:none;color:var(--ink)}
.lista a:hover{border-color:var(--ac)}
.lista b{display:block;font-size:18px;line-height:1.3}.lista small{display:block;color:var(--sub);font-size:15px;margin-top:4px}
.compras{display:grid;gap:10px;margin-top:14px}
.prod{display:grid;grid-template-columns:44px minmax(0,1fr) auto;gap:14px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:12px 16px;text-decoration:none!important;color:var(--ink)!important}
.prod:hover{border-color:var(--ac)}
.prod .ic{width:44px;height:44px;border-radius:12px;display:grid;place-items:center;background:color-mix(in srgb,var(--ac) 14%,transparent);color:var(--ac)}
.prod .ic svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.prod b{display:block;line-height:1.3}.prod small{display:block;color:var(--sub);font-size:14.5px;line-height:1.4}
.prod .ir{font-weight:600;font-size:14px;white-space:nowrap;color:light-dark(#16804f,#5ad59a)}
.aviso{font-size:13.5px;color:var(--sub);margin-top:8px;line-height:1.5}
footer{border-top:1px solid var(--line);color:var(--sub);font-size:14px;padding:26px max(5vw,18px) 36px}
footer .in{max-width:1080px;margin:0 auto;display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px}
`;

const icDescarga = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M5 14.5v3A2.5 2.5 0 0 0 7.5 20h9a2.5 2.5 0 0 0 2.5-2.5v-3"/></svg>';

// contador de visitas sin cookies + aviso cuando alguien pulsa "Descargar" desde una guia
const contador = lang => `<script data-goatcounter="${GOATCOUNTER}" async src="https://gc.zgo.at/count.js"></script>
<script>document.addEventListener("click",function(e){var a=e.target.closest("a[href]");if(!a||!window.goatcounter||!window.goatcounter.count)return;var h=a.getAttribute("href");if(h===${JSON.stringify(DESCARGA)})window.goatcounter.count({path:"descarga-guia-${lang}",title:"descarga",event:true});else if((a.rel||"").indexOf("sponsored")>=0)window.goatcounter.count({path:"amazon-guia-${lang}",title:"amazon",event:true});});</script>`;

function pagina({ lang, titulo, desc, url, alterno, migas, h1, intro, fecha, cuerpo, ld }) {
  const t = L[lang];
  const urlEs = lang === "es" ? url : alterno, urlEn = lang === "en" ? url : alterno;
  return `<!DOCTYPE html>
<html lang="${lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(titulo)}</title>
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${url}">
<link rel="alternate" hreflang="es" href="${urlEs}">
<link rel="alternate" hreflang="en" href="${urlEn}">
<link rel="alternate" hreflang="x-default" href="${urlEn}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="MiDeck">
<meta property="og:title" content="${esc(titulo)}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:url" content="${url}">
<meta property="og:locale" content="${t.locale}">
<meta property="og:image" content="${WEB}compartir.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="${ICONO}">
<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>${CSS}</style>
</head>
<body>
<header class="top"><div class="in">
  <a class="logo" href="${t.inicio}"><i><b></b><b></b><b></b><b></b></i>MiDeck</a>
  <nav><a href="${urlIndice(lang)}">${t.nav}</a><a href="${t.inicio}#descargar">${lang === "es" ? "Descargar" : "Download"}</a><a class="lang" hreflang="${t.otro}" href="${alterno}">${t.otro.toUpperCase()}</a></nav>
</div></header>
<section class="hero"><div class="in">
  <div class="migas">${migas.map(([n, u]) => u ? `<a href="${u}">${esc(n)}</a>` : esc(n)).join(" › ")}</div>
  <h1>${esc(h1)}</h1>
  <p>${esc(intro)}</p>
  ${fecha ? `<div class="fecha">${t.act}: <time datetime="${fecha}">${fecha.split("-").reverse().join("/")}</time></div>` : ""}
</div></section>
<main class="main"><div class="in">
${cuerpo}
</div></main>
<footer><div class="in"><span>© 2026 MiDeck · <a href="${urlIndice(lang)}">${t.todas}</a></span><span>${t.marcas}</span></div></footer>
${contador(lang)}
</body>
</html>
`;
}

const cta = lang => { const t = L[lang]; return `<section class="cta"><h2>${t.ctaH}</h2><p>${t.ctaP}</p><div class="btns"><a class="btn pri" href="${DESCARGA}">${icDescarga}${t.ctaBtn}</a><a class="btn sec" href="${t.inicio}">${t.ctaVer}</a></div></section>`; };
const compras = (lang, claves) => { if (!claves || !claves.length) return ""; const t = L[lang];
  return `<h2>${t.compH}</h2><div class="compras">${claves.map(k => { const p = AMAZON[k]; if (!p) throw new Error("producto no existe: " + k);
    return `<a class="prod" href="${p.url}" target="_blank" rel="sponsored nofollow noopener"><span class="ic"><svg viewBox="0 0 24 24" aria-hidden="true">${p.icono}</svg></span><span><b>${esc(p[lang][0])}</b><small>${esc(p[lang][1])}</small></span><span class="ir">${t.compVer} ›</span></a>`; }).join("")}</div><p class="aviso">${t.compAviso}</p>`; };
const lista = (lang, guias) => `<ul class="lista">${guias.map(g => `<li><a href="${urlGuia(lang, g)}"><b>${esc(g[lang].titulo)}</b><small>${esc(g[lang].desc)}</small></a></li>`).join("")}</ul>`;

function escribir(rel, html) {
  const f = path.join(DOCS, rel, "index.html");
  fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f, html);
  console.log("escrito docs/" + rel + "index.html");
}

function construirGuias() {
  const urls = [];
  for (const lang of ["es", "en"]) {
    const t = L[lang], otro = t.otro;
    for (const g of GUIAS) {
      const d = g[lang], url = urlGuia(lang, g);
      const faqHtml = d.faq.length ? `<h2>${t.faq}</h2>` + d.faq.map(([q, a]) => `<details open><summary>${esc(q)}</summary><p>${esc(a)}</p></details>`).join("") : "";
      const otras = GUIAS.filter(x => x !== g);
      const cuerpo = enlazar(d.cuerpo, lang).trim() + "\n" + compras(lang, g.compras) + "\n" + cta(lang) + "\n" + faqHtml + `\n<h2>${t.mas}</h2>` + lista(lang, otras);
      const ld = { "@context": "https://schema.org", "@graph": [
        { "@type": "Article", headline: d.titulo, description: d.desc, inLanguage: lang, datePublished: g.fecha, dateModified: g.fecha,
          mainEntityOfPage: url, image: WEB + "compartir.jpg", author: { "@type": "Organization", name: "MiDeck", url: t.inicio },
          publisher: { "@type": "Organization", name: "MiDeck", url: t.inicio } },
        { "@type": "FAQPage", mainEntity: d.faq.map(([q, a]) => ({ "@type": "Question", name: q, acceptedAnswer: { "@type": "Answer", text: a } })) },
        { "@type": "BreadcrumbList", itemListElement: [
          { "@type": "ListItem", position: 1, name: "MiDeck", item: t.inicio },
          { "@type": "ListItem", position: 2, name: t.nav, item: urlIndice(lang) },
          { "@type": "ListItem", position: 3, name: d.corto, item: url }] }
      ] };
      escribir(t.carpeta + d.slug + "/", pagina({ lang, titulo: d.titulo + " | MiDeck", desc: d.desc, url, alterno: urlGuia(otro, g),
        migas: [["MiDeck", t.inicio], [t.nav, urlIndice(lang)], [d.corto]], h1: d.titulo, intro: d.intro, fecha: g.fecha, cuerpo, ld }));
      urls.push({ url, es: urlGuia("es", g), en: urlGuia("en", g), fecha: g.fecha });
    }
    const url = urlIndice(lang);
    const ld = { "@context": "https://schema.org", "@type": "CollectionPage", name: t.indiceTitulo, description: t.indiceDesc, url, inLanguage: lang };
    escribir(t.carpeta, pagina({ lang, titulo: t.indiceTitulo, desc: t.indiceDesc, url, alterno: urlIndice(otro),
      migas: [["MiDeck", t.inicio], [t.nav]], h1: t.indiceH1, intro: t.indiceIntro, cuerpo: lista(lang, GUIAS) + "\n" + cta(lang), ld }));
    urls.push({ url, es: urlIndice("es"), en: urlIndice("en"), fecha: GUIAS.map(g => g.fecha).sort().pop() });
  }
  return urls;
}

// lista para la portada: [{titulo, desc, url}] por idioma
const listaPortada = lang => ({ todas: urlIndice(lang), guias: GUIAS.map(g => ({ titulo: g[lang].corto, desc: g[lang].desc, url: urlGuia(lang, g) })) });

module.exports = { construirGuias, listaPortada, urlIndice };
if (require.main === module) construirGuias();
