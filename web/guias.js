// Textos de las guias de la web (para atraer visitas desde Google).
// Cada guia tiene version en espanol (es) y en ingles (en).
// Para cambiar un texto: editalo aqui y ejecuta  node web/construir_web.js
// "cuerpo" es HTML sencillo: <h2>, <p>, <ul>/<ol>, <strong>. Los enlaces a la portada se escriben {WEB}.
module.exports = [
{
  id: "tablet-stream-deck",
  fecha: "2026-12-13",
  compras: ["cable", "soporte", "tablet"],   // productos de Amazon que salen en la guia (ver AMAZON en construir_guias.js)
  es: {
    slug: "tablet-android-como-stream-deck",
    titulo: "Cómo usar tu tablet Android como Stream Deck gratis (por USB)",
    corto: "Usar tu tablet Android como Stream Deck",
    desc: "Guía paso a paso para convertir una tablet o móvil Android en un Stream Deck gratis para tu PC con Windows: botones, música, Discord y volumen por cable USB.",
    intro: "Un Stream Deck cuesta entre 80 y 150 € según el modelo. Si tienes una tablet o un móvil Android en un cajón, puedes conseguir lo mismo gratis en unos 10 minutos. En esta guía te explico cómo hacerlo por cable USB, sin Wi‑Fi y sin instalar nada en la tablet.",
    cuerpo: `
<h2>Qué necesitas</h2>
<ul>
<li>Un PC con <strong>Windows 10 u 11</strong>.</li>
<li>Una <strong>tablet o móvil Android</strong> con Chrome. Vale casi cualquiera, también una vieja. Lo ideal es de 8 pulgadas o más.</li>
<li>Un <strong>cable USB de datos</strong> (no uno que solo carga; si dudas, usa el que venía con la tablet).</li>
<li><strong>MiDeck</strong>, un programa gratuito para Windows que convierte la tablet en el panel de control del PC.</li>
</ul>

<h2>Paso 1: instala MiDeck en el PC</h2>
<p>Descarga el instalador desde la <a href="{WEB}#descargar">página de MiDeck</a> y ábrelo. Se queda funcionando en segundo plano, sin ventanas.</p>
<p>Es posible que Windows muestre «Windows protegió su PC». Pasa con cualquier programa nuevo que aún conoce poca gente: pulsa <strong>Más información</strong> y luego <strong>Ejecutar de todas formas</strong>. El código de MiDeck es público en GitHub.</p>

<h2>Paso 2: activa la depuración USB en la tablet</h2>
<p>Es un ajuste de Android que permite que la tablet y el PC hablen por el cable. Solo se hace una vez:</p>
<ol>
<li>Abre <strong>Ajustes › Acerca de la tablet</strong> (en Samsung, dentro de «Información de software»).</li>
<li>Toca <strong>7 veces</strong> «Número de compilación» hasta que diga que ya eres desarrollador.</li>
<li>Vuelve a Ajustes, entra en <strong>Opciones de desarrollador</strong> y activa <strong>Depuración USB</strong>.</li>
</ol>
<p>Si tu marca lo tiene en otro sitio, mira la <a href="{GUIA:depuracion-usb}">guía de la depuración USB por marcas</a>.</p>

<h2>Paso 3: enchufa el cable</h2>
<p>Conecta la tablet al PC. Aparecerá un aviso «¿Permitir depuración USB?»: marca «Permitir siempre desde este ordenador» y acepta. El panel de MiDeck se abre solo en Chrome.</p>
<p>Truco: en el menú de Chrome, elige <strong>Añadir a pantalla de inicio</strong>. Así se abre a pantalla completa, como una app.</p>

<h2>Qué puedes hacer con tu «Stream Deck» casero</h2>
<ul>
<li><strong>Atajos</strong>: abre cualquier programa con su icono real o lanza atajos de teclado. Se editan desde la propia tablet.</li>
<li><strong>Música</strong>: carátula, canción y controles de Spotify o de lo que esté sonando.</li>
<li><strong>Discord</strong>: silencia el micro o los cascos con un toque.</li>
<li><strong>Volumen de cada app</strong>: juego, música y chat por separado, y cambio entre altavoces y cascos.</li>
<li><strong>Extras que un Stream Deck no tiene</strong>: agenda de Google Calendar, el tiempo, avisos de WhatsApp y Discord, y un reloj grande cuando no la usas.</li>
</ul>

<h2>¿Por qué por cable y no por Wi‑Fi?</h2>
<p>La mayoría de apps tipo Stream Deck para móvil funcionan por Wi‑Fi. Funciona, pero a veces hay retraso, se desconecta o hay que tocar el cortafuegos. Por cable la respuesta es inmediata, la tablet se carga mientras la usas y no depende de tu red. Además, nada sale de tu PC.</p>

<h2>Si algo no funciona</h2>
<ul>
<li><strong>No sale el aviso de depuración</strong>: prueba otro cable (muchos solo cargan) u otro puerto USB del PC.</li>
<li><strong>El panel no se abre</strong>: desenchufa y vuelve a enchufar. MiDeck se reconecta solo.</li>
<li><strong>Se ve pequeño</strong>: gira la tablet en horizontal; en móviles pequeños se ve más apretado.</li>
</ul>`,
    faq: [
      ["¿Necesito instalar algo en la tablet?", "No. MiDeck se instala solo en el PC. La tablet usa Chrome, que ya viene con Android."],
      ["¿Funciona con un iPad?", "Por ahora no: MiDeck usa la conexión USB de Android."],
      ["¿Cuánto cuesta?", "Nada. MiDeck es gratis y sin anuncios."]
    ]
  },
  en: {
    slug: "use-android-tablet-as-stream-deck",
    titulo: "How to use your Android tablet as a Stream Deck for free (over USB)",
    corto: "Use your Android tablet as a Stream Deck",
    desc: "Step-by-step guide to turn an Android tablet or phone into a free Stream Deck for your Windows PC: buttons, music, Discord and volume over a USB cable.",
    intro: "A Stream Deck costs around $80 to $150 depending on the model. If you have an Android tablet or phone sitting in a drawer, you can get the same thing for free in about 10 minutes. This guide shows you how to do it over a USB cable, with no Wi‑Fi and nothing to install on the tablet.",
    cuerpo: `
<h2>What you need</h2>
<ul>
<li>A PC running <strong>Windows 10 or 11</strong>.</li>
<li>An <strong>Android tablet or phone</strong> with Chrome. Almost any will do, old ones included. 8 inches or larger is ideal.</li>
<li>A <strong>USB data cable</strong> (not a charge-only one; if in doubt, use the one that came with the tablet).</li>
<li><strong>MiDeck</strong>, a free Windows program that turns the tablet into your PC's control panel.</li>
</ul>

<h2>Step 1: install MiDeck on your PC</h2>
<p>Download the installer from the <a href="{WEB}#descargar">MiDeck page</a> and run it. It keeps running in the background, with no windows.</p>
<p>Windows may show "Windows protected your PC". That happens with any new program not many people have run yet: click <strong>More info</strong> and then <strong>Run anyway</strong>. MiDeck's code is public on GitHub.</p>

<h2>Step 2: turn on USB debugging on the tablet</h2>
<p>It's an Android setting that lets the tablet and the PC talk over the cable. You only do it once:</p>
<ol>
<li>Open <strong>Settings › About tablet</strong> (on Samsung, inside "Software information").</li>
<li>Tap "Build number" <strong>7 times</strong> until it says you're a developer.</li>
<li>Go back to Settings, open <strong>Developer options</strong> and turn on <strong>USB debugging</strong>.</li>
</ol>
<p>If your brand hides it somewhere else, see the <a href="{GUIA:depuracion-usb}">USB debugging guide by brand</a>.</p>

<h2>Step 3: plug in the cable</h2>
<p>Connect the tablet to the PC. You'll see "Allow USB debugging?": tick "Always allow from this computer" and accept. The MiDeck panel opens in Chrome by itself.</p>
<p>Tip: in Chrome's menu, choose <strong>Add to Home screen</strong>. It will then open full screen, like an app.</p>

<h2>What your DIY Stream Deck can do</h2>
<ul>
<li><strong>Shortcuts</strong>: open any program with its real icon or fire keyboard shortcuts. Edit them right on the tablet.</li>
<li><strong>Music</strong>: cover art, track and controls for Spotify or whatever is playing.</li>
<li><strong>Discord</strong>: mute your mic or deafen in one tap.</li>
<li><strong>Per-app volume</strong>: game, music and chat separately, plus switching between speakers and headphones.</li>
<li><strong>Extras a Stream Deck doesn't have</strong>: Google Calendar agenda, weather, WhatsApp and Discord notifications, and a big clock when idle.</li>
</ul>

<h2>Why a cable and not Wi‑Fi?</h2>
<p>Most Stream Deck-style phone apps work over Wi‑Fi. That works, but there can be lag, dropouts or firewall fiddling. Over a cable the response is instant, the tablet charges while you use it and it doesn't depend on your network. And nothing leaves your PC.</p>

<h2>If something doesn't work</h2>
<ul>
<li><strong>No USB debugging prompt</strong>: try another cable (many only charge) or another USB port on the PC.</li>
<li><strong>The panel doesn't open</strong>: unplug and plug it back in. MiDeck reconnects by itself.</li>
<li><strong>It looks small</strong>: turn the tablet landscape; small phones feel cramped.</li>
</ul>`,
    faq: [
      ["Do I need to install anything on the tablet?", "No. MiDeck is installed on the PC only. The tablet uses Chrome, which comes with Android."],
      ["Does it work with an iPad?", "Not yet: MiDeck uses Android's USB connection."],
      ["How much does it cost?", "Nothing. MiDeck is free and has no ads."]
    ]
  }
},
{
  id: "alternativa-stream-deck",
  fecha: "2026-12-13",
  compras: ["tablet", "soporte"],   // productos de Amazon que salen en la guia (ver AMAZON en construir_guias.js)
  es: {
    slug: "alternativa-gratis-stream-deck",
    titulo: "Alternativas gratis a Stream Deck: comparativa para usar con tablet o móvil",
    corto: "Alternativas gratis a Stream Deck",
    desc: "Comparamos las alternativas gratis a Stream Deck para Windows: MiDeck, Macro Deck, Touch Portal y Deckboard. Cuál elegir según uses cable o Wi‑Fi.",
    intro: "Un Stream Deck es muy cómodo, pero no hace falta gastarse dinero para tener botones a mano. Hay programas que convierten una tablet o un móvil que ya tienes en un panel de control. Aquí tienes los más conocidos y en qué se diferencian.",
    cuerpo: `
<h2>Lo que cuesta un Stream Deck</h2>
<p>Los Stream Deck de Elgato van más o menos de 80 € (Mini, 6 botones) a 150 € (MK.2, 15 botones), y más en los modelos grandes. Elgato también tiene una app para móvil, pero la versión completa es de pago por suscripción.</p>

<h2>Las alternativas gratis, de un vistazo</h2>
<div class="tabla"><table>
<thead><tr><th>Programa</th><th>Conexión</th><th>Precio</th><th>Lo mejor</th></tr></thead>
<tbody>
<tr><td><strong>MiDeck</strong></td><td>Cable USB</td><td>Gratis, sin anuncios</td><td>Sin Wi‑Fi y sin instalar nada en la tablet. Música, Discord, volumen por app, agenda y avisos.</td></tr>
<tr><td>Macro Deck</td><td>Wi‑Fi</td><td>Gratis, código abierto</td><td>Muchos plugins y botones a medida.</td></tr>
<tr><td>Touch Portal</td><td>Wi‑Fi o USB</td><td>Versión gratis con límites; Pro de pago</td><td>Muy configurable, popular entre streamers.</td></tr>
<tr><td>Deckboard</td><td>Wi‑Fi</td><td>Versión gratis; Pro de pago</td><td>Sencillo de empezar.</td></tr>
</tbody></table></div>
<p>Los precios y funciones de otros programas pueden cambiar: revisa su web antes de decidir.</p>

<h2>¿Cuál elegir?</h2>
<ul>
<li><strong>Si quieres algo que funcione al enchufar y olvidarte</strong>: MiDeck. Va por cable, se reconecta solo y la tablet se carga mientras la usas.</li>
<li><strong>Si te gusta trastear y crear macros complejas</strong>: Macro Deck o Touch Portal.</li>
<li><strong>Si tu tablet no está cerca del PC</strong>: una opción por Wi‑Fi.</li>
</ul>

<h2>Qué tiene de diferente MiDeck</h2>
<p>Está pensado para jugar y trabajar con una sola pantalla: ver la música, silenciar Discord y cambiar el volumen del juego sin salir de la partida. Va por el cable, así que enchufas y aparece el panel, sin depender del Wi‑Fi. Y además de los botones, enseña la agenda, el tiempo y quién te escribe por WhatsApp.</p>

<h2>Cómo probarlo</h2>
<p>Solo necesitas Windows 10 u 11, una tablet o móvil Android con Chrome y un cable USB de datos. Sigue la <a href="{GUIA:tablet-stream-deck}">guía paso a paso</a> o ve directo a la <a href="{WEB}#descargar">descarga</a>.</p>`,
    faq: [
      ["¿Hay alguna alternativa a Stream Deck totalmente gratis?", "Sí. MiDeck y Macro Deck son gratis del todo. Touch Portal y Deckboard tienen versión gratis con funciones de pago."],
      ["¿Puedo usar un móvil en vez de una tablet?", "Sí, cualquier Android con Chrome. En pantallas pequeñas caben menos botones."],
      ["¿Es mejor por cable o por Wi‑Fi?", "Por cable responde al momento y no depende de tu red. Por Wi‑Fi puedes tener la tablet más lejos."]
    ]
  },
  en: {
    slug: "free-stream-deck-alternative",
    titulo: "Free Stream Deck alternatives: comparison for tablets and phones",
    corto: "Free Stream Deck alternatives",
    desc: "We compare free Stream Deck alternatives for Windows: MiDeck, Macro Deck, Touch Portal and Deckboard. Which to pick depending on cable or Wi‑Fi.",
    intro: "A Stream Deck is handy, but you don't need to spend money to have buttons at hand. Several programs turn a tablet or phone you already own into a control panel. Here are the best known ones and how they differ.",
    cuerpo: `
<h2>What a Stream Deck costs</h2>
<p>Elgato's Stream Decks range from about $80 (Mini, 6 keys) to $150 (MK.2, 15 keys), and more for the big models. Elgato also has a phone app, but the full version is a paid subscription.</p>

<h2>Free alternatives at a glance</h2>
<div class="tabla"><table>
<thead><tr><th>Program</th><th>Connection</th><th>Price</th><th>Best at</th></tr></thead>
<tbody>
<tr><td><strong>MiDeck</strong></td><td>USB cable</td><td>Free, no ads</td><td>No Wi‑Fi and nothing to install on the tablet. Music, Discord, per-app volume, agenda and notifications.</td></tr>
<tr><td>Macro Deck</td><td>Wi‑Fi</td><td>Free, open source</td><td>Lots of plugins and custom buttons.</td></tr>
<tr><td>Touch Portal</td><td>Wi‑Fi or USB</td><td>Free version with limits; paid Pro</td><td>Highly configurable, popular with streamers.</td></tr>
<tr><td>Deckboard</td><td>Wi‑Fi</td><td>Free version; paid Pro</td><td>Easy to get started.</td></tr>
</tbody></table></div>
<p>Other programs' prices and features may change: check their sites before deciding.</p>

<h2>Which one should you pick?</h2>
<ul>
<li><strong>If you want something that just works when you plug it in</strong>: MiDeck. It runs over the cable, reconnects by itself and charges the tablet while you use it.</li>
<li><strong>If you like tinkering with complex macros</strong>: Macro Deck or Touch Portal.</li>
<li><strong>If your tablet isn't near the PC</strong>: a Wi‑Fi option.</li>
</ul>

<h2>What makes MiDeck different</h2>
<p>It's made for gaming and working on a single screen: see what's playing, mute Discord and change game volume without leaving the match. It runs over the cable, so you plug in and the panel appears, with no Wi‑Fi involved. And besides buttons, it shows your agenda, the weather and who's messaging you on WhatsApp.</p>

<h2>How to try it</h2>
<p>All you need is Windows 10 or 11, an Android tablet or phone with Chrome and a USB data cable. Follow the <a href="{GUIA:tablet-stream-deck}">step-by-step guide</a> or go straight to the <a href="{WEB}#descargar">download</a>.</p>`,
    faq: [
      ["Is there a completely free Stream Deck alternative?", "Yes. MiDeck and Macro Deck are fully free. Touch Portal and Deckboard have free versions with paid features."],
      ["Can I use a phone instead of a tablet?", "Yes, any Android with Chrome. Small screens fit fewer buttons."],
      ["Is cable or Wi‑Fi better?", "A cable responds instantly and doesn't depend on your network. Wi‑Fi lets the tablet sit further away."]
    ]
  }
},
{
  id: "tablet-vieja",
  fecha: "2026-12-13",
  compras: ["soporte", "cable"],   // productos de Amazon que salen en la guia (ver AMAZON en construir_guias.js)
  es: {
    slug: "que-hacer-con-una-tablet-vieja",
    titulo: "Qué hacer con una tablet vieja: conviértela en el panel de control de tu PC",
    corto: "Qué hacer con una tablet vieja",
    desc: "¿Tienes una tablet Android vieja en un cajón? Conviértela gratis en un panel para tu PC: música, Discord, volumen, agenda y reloj, conectada por USB.",
    intro: "Casi todos tenemos una tablet que ya va lenta para ver vídeos o jugar. Antes de tirarla o venderla por cuatro duros, dale un trabajo nuevo al lado de tu monitor: ser el panel de control de tu PC.",
    cuerpo: `
<h2>Por qué una tablet vieja es perfecta para esto</h2>
<ul>
<li><strong>No necesita potencia</strong>: el panel es una página en Chrome. Todo el trabajo lo hace el PC.</li>
<li><strong>No importa la batería</strong>: va enchufada por USB, así que se carga mientras la usas.</li>
<li><strong>Da igual la versión de Android</strong> mientras tenga Chrome.</li>
<li><strong>Le das una segunda vida</strong> en lugar de que acabe en la basura.</li>
</ul>

<h2>Qué puede hacer junto a tu PC</h2>
<ul>
<li>Enseñar <strong>la canción que suena</strong> con su carátula y controlarla.</li>
<li><strong>Silenciar Discord</strong> o los cascos con un toque.</li>
<li>Cambiar el <strong>volumen de cada app</strong> por separado: juego, música y chat.</li>
<li>Tener a la vista <strong>la hora, tu agenda y el tiempo</strong>.</li>
<li>Avisarte de quién te escribe por <strong>WhatsApp o Discord</strong> sin salir del juego.</li>
<li>Abrir programas con <strong>atajos</strong>, como un Stream Deck.</li>
<li>Cuando no la usas, un <strong>reloj grande</strong> con lo próximo que tienes, con el brillo bajado.</li>
</ul>

<h2>Cómo hacerlo en 10 minutos</h2>
<ol>
<li>Instala <a href="{WEB}">MiDeck</a> en tu PC con Windows 10 u 11. Es gratis.</li>
<li>En la tablet, activa la <a href="{GUIA:depuracion-usb}">depuración USB</a>.</li>
<li>Enchúfala al PC con un cable USB de datos y acepta el aviso. El panel se abre solo.</li>
</ol>
<p>Tienes todos los detalles en la <a href="{GUIA:tablet-stream-deck}">guía paso a paso</a>.</p>

<h2>Consejos para colocarla</h2>
<ul>
<li>Un <strong>soporte</strong> sencillo la deja de pie junto al monitor o debajo.</li>
<li>Si la torre está lejos, usa un <strong>cable USB de 2 m</strong> que sea de datos.</li>
<li>Ponla en <strong>horizontal</strong> y añade el panel a la pantalla de inicio para verlo a pantalla completa.</li>
</ul>

<h2>Otras ideas para una tablet vieja</h2>
<p>También puede servir de marco de fotos, mando para la tele, libro de recetas en la cocina o lector de libros. Pero si pasas muchas horas en el PC, tenerla como panel es de lo que más se nota en el día a día.</p>`,
    faq: [
      ["¿Mi tablet es demasiado vieja?", "Si tiene Chrome y conexión USB, lo normal es que funcione. El trabajo pesado lo hace el PC."],
      ["¿Se estropea la batería por tenerla siempre enchufada?", "Las baterías sufren algo con la carga continua. Si tu tablet tiene opción de limitar la carga al 80–85 %, actívala."],
      ["¿Y si tengo un móvil viejo en vez de tablet?", "También vale. En pantallas pequeñas se ve más apretado, pero funciona."]
    ]
  },
  en: {
    slug: "what-to-do-with-an-old-tablet",
    titulo: "What to do with an old tablet: turn it into your PC's control panel",
    corto: "What to do with an old tablet",
    desc: "Got an old Android tablet in a drawer? Turn it into a free control panel for your PC: music, Discord, volume, agenda and clock, connected over USB.",
    intro: "Most of us have a tablet that's too slow for videos or games now. Before you throw it away or sell it for pennies, give it a new job next to your monitor: being your PC's control panel.",
    cuerpo: `
<h2>Why an old tablet is perfect for this</h2>
<ul>
<li><strong>It doesn't need power</strong>: the panel is a page in Chrome. The PC does all the work.</li>
<li><strong>The battery doesn't matter</strong>: it's plugged in over USB, so it charges while you use it.</li>
<li><strong>The Android version doesn't matter</strong> as long as it has Chrome.</li>
<li><strong>You give it a second life</strong> instead of throwing it out.</li>
</ul>

<h2>What it can do next to your PC</h2>
<ul>
<li>Show <strong>what's playing</strong> with cover art, and control it.</li>
<li><strong>Mute Discord</strong> or deafen in one tap.</li>
<li>Change <strong>each app's volume</strong> separately: game, music and chat.</li>
<li>Keep <strong>the time, your agenda and the weather</strong> in view.</li>
<li>Tell you who's messaging you on <strong>WhatsApp or Discord</strong> without leaving your game.</li>
<li>Open programs with <strong>shortcuts</strong>, like a Stream Deck.</li>
<li>When idle, a <strong>big clock</strong> with what's next, dimmed.</li>
</ul>

<h2>How to do it in 10 minutes</h2>
<ol>
<li>Install <a href="{WEB}">MiDeck</a> on your Windows 10 or 11 PC. It's free.</li>
<li>On the tablet, turn on <a href="{GUIA:depuracion-usb}">USB debugging</a>.</li>
<li>Plug it into the PC with a USB data cable and accept the prompt. The panel opens by itself.</li>
</ol>
<p>All the details are in the <a href="{GUIA:tablet-stream-deck}">step-by-step guide</a>.</p>

<h2>Tips for placing it</h2>
<ul>
<li>A simple <strong>stand</strong> keeps it upright next to or below your monitor.</li>
<li>If your tower is far away, use a <strong>2 m USB data cable</strong>.</li>
<li>Turn it <strong>landscape</strong> and add the panel to the home screen for full screen.</li>
</ul>

<h2>Other ideas for an old tablet</h2>
<p>It can also be a photo frame, a TV remote, a kitchen recipe book or an e-reader. But if you spend a lot of hours at your PC, using it as a panel is one of the things you'll notice most day to day.</p>`,
    faq: [
      ["Is my tablet too old?", "If it has Chrome and a USB port, it will most likely work. The PC does the heavy lifting."],
      ["Will keeping it plugged in ruin the battery?", "Batteries do wear a bit with constant charging. If your tablet can limit charging to 80–85%, turn that on."],
      ["What if I have an old phone instead?", "That works too. Small screens feel cramped, but it works."]
    ]
  }
},
{
  id: "depuracion-usb",
  fecha: "2026-12-13",
  compras: ["cable"],   // productos de Amazon que salen en la guia (ver AMAZON en construir_guias.js)
  es: {
    slug: "activar-depuracion-usb-android",
    titulo: "Cómo activar la depuración USB en Android (Samsung, Xiaomi, Lenovo y más)",
    corto: "Activar la depuración USB en Android",
    desc: "Activa la depuración USB en tu tablet o móvil Android paso a paso: Samsung, Xiaomi, Lenovo, Huawei y otras marcas. Qué es, para qué sirve y si es seguro.",
    intro: "La depuración USB es un ajuste escondido de Android que permite que un ordenador se comunique con tu tablet o móvil por el cable. Hace falta para programas como MiDeck. Se activa en un minuto y solo una vez.",
    cuerpo: `
<h2>Paso 1: desbloquea las Opciones de desarrollador</h2>
<p>Busca el «Número de compilación» y tócalo <strong>7 veces seguidas</strong>. Te pedirá el PIN y dirá «Ya eres desarrollador». Dónde está según la marca:</p>
<ul>
<li><strong>Samsung</strong>: Ajustes › Acerca de la tablet › Información de software › Número de compilación.</li>
<li><strong>Xiaomi / Redmi / POCO</strong>: Ajustes › Sobre la tablet › toca 7 veces «Versión de HyperOS» o «Versión de MIUI».</li>
<li><strong>Lenovo, Motorola, Google Pixel y Android puro</strong>: Ajustes › Acerca de la tablet › Número de compilación.</li>
<li><strong>Huawei / Honor</strong>: Ajustes › Acerca de la tablet › Número de compilación.</li>
<li><strong>OnePlus, Oppo, Realme</strong>: Ajustes › Acerca del dispositivo › Versión › Número de compilación.</li>
</ul>
<p>Si no lo encuentras, escribe «compilación» en el buscador de Ajustes.</p>

<h2>Paso 2: activa la depuración USB</h2>
<ol>
<li>Vuelve a Ajustes y entra en <strong>Opciones de desarrollador</strong> (suele estar en Sistema, o al final de la lista).</li>
<li>Activa <strong>Depuración USB</strong> y acepta el aviso.</li>
<li>En Xiaomi activa también <strong>Depuración USB (ajustes de seguridad)</strong> si aparece.</li>
</ol>

<h2>Paso 3: conecta al PC y acepta</h2>
<p>Al enchufar la tablet al ordenador aparecerá «¿Permitir depuración USB?». Marca <strong>Permitir siempre desde este ordenador</strong> y pulsa Permitir. Con MiDeck instalado, el panel se abre solo.</p>

<h2>¿Es seguro?</h2>
<p>Sí, si solo aceptas el aviso en <strong>ordenadores tuyos</strong>. La depuración USB solo da acceso al ordenador que aceptas, y solo por el cable. Si algún día enchufas la tablet a un PC que no conoces, no aceptes el aviso. Puedes desactivarla cuando quieras en el mismo sitio.</p>

<h2>No aparece el aviso al enchufar</h2>
<ul>
<li>Prueba <strong>otro cable</strong>: muchos cables solo cargan y no pasan datos.</li>
<li>Prueba <strong>otro puerto USB</strong>, mejor uno de la parte de atrás del PC.</li>
<li>Desliza la barra de notificaciones y cambia el modo USB a <strong>Transferencia de archivos</strong>.</li>
<li>En Opciones de desarrollador, pulsa <strong>Revocar autorizaciones de depuración USB</strong> y vuelve a enchufar.</li>
<li>En algunas marcas, Windows necesita el <strong>driver USB del fabricante</strong>; se descarga desde su web.</li>
</ul>`,
    faq: [
      ["¿La depuración USB borra algo o anula la garantía?", "No. Es un ajuste normal de Android: no borra nada ni toca la garantía."],
      ["¿Tengo que activarla cada vez?", "No. Una vez activada se queda así hasta que la quites."],
      ["¿Gasta más batería?", "No de forma apreciable."]
    ]
  },
  en: {
    slug: "enable-usb-debugging-android",
    titulo: "How to enable USB debugging on Android (Samsung, Xiaomi, Lenovo and more)",
    corto: "Enable USB debugging on Android",
    desc: "Enable USB debugging on your Android tablet or phone step by step: Samsung, Xiaomi, Lenovo, Huawei and other brands. What it is, what it's for and whether it's safe.",
    intro: "USB debugging is a hidden Android setting that lets a computer talk to your tablet or phone over the cable. Programs like MiDeck need it. It takes a minute and you only do it once.",
    cuerpo: `
<h2>Step 1: unlock Developer options</h2>
<p>Find "Build number" and tap it <strong>7 times in a row</strong>. It will ask for your PIN and say "You are now a developer". Where it is by brand:</p>
<ul>
<li><strong>Samsung</strong>: Settings › About tablet › Software information › Build number.</li>
<li><strong>Xiaomi / Redmi / POCO</strong>: Settings › About tablet › tap "HyperOS version" or "MIUI version" 7 times.</li>
<li><strong>Lenovo, Motorola, Google Pixel and stock Android</strong>: Settings › About tablet › Build number.</li>
<li><strong>Huawei / Honor</strong>: Settings › About tablet › Build number.</li>
<li><strong>OnePlus, Oppo, Realme</strong>: Settings › About device › Version › Build number.</li>
</ul>
<p>If you can't find it, type "build" in the Settings search bar.</p>

<h2>Step 2: turn on USB debugging</h2>
<ol>
<li>Go back to Settings and open <strong>Developer options</strong> (usually under System, or at the bottom of the list).</li>
<li>Turn on <strong>USB debugging</strong> and accept the warning.</li>
<li>On Xiaomi, also turn on <strong>USB debugging (Security settings)</strong> if it appears.</li>
</ol>

<h2>Step 3: connect to the PC and accept</h2>
<p>When you plug the tablet into the computer you'll see "Allow USB debugging?". Tick <strong>Always allow from this computer</strong> and tap Allow. With MiDeck installed, the panel opens by itself.</p>

<h2>Is it safe?</h2>
<p>Yes, as long as you only accept the prompt on <strong>your own computers</strong>. USB debugging only gives access to the computer you approve, and only over the cable. If you ever plug the tablet into a PC you don't know, don't accept the prompt. You can turn it off anytime in the same place.</p>

<h2>No prompt when plugging in</h2>
<ul>
<li>Try <strong>another cable</strong>: many cables only charge and don't carry data.</li>
<li>Try <strong>another USB port</strong>, ideally one on the back of the PC.</li>
<li>Pull down the notification shade and set the USB mode to <strong>File transfer</strong>.</li>
<li>In Developer options, tap <strong>Revoke USB debugging authorizations</strong> and plug in again.</li>
<li>Some brands need the <strong>manufacturer's USB driver</strong> on Windows; download it from their site.</li>
</ul>`,
    faq: [
      ["Does USB debugging erase anything or void the warranty?", "No. It's a normal Android setting: it doesn't erase anything or affect the warranty."],
      ["Do I have to turn it on every time?", "No. Once on, it stays on until you turn it off."],
      ["Does it drain the battery?", "Not noticeably."]
    ]
  }
}
];
