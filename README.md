# MiDeck

Convierte una tablet (o un móvil) Android en el panel de control de tu PC con Windows, por cable USB.
Música con carátula, Discord, volumen por app y salida de audio, agenda de Google Calendar, el tiempo,
avisos de WhatsApp y Discord, pantalla de reposo, YouTube y archivos entre el PC y la tablet.

- **Sin Wi‑Fi:** la tablet ve el PC por el cable gracias a `adb reverse`.
- **Nada que instalar en la tablet:** el panel es una web que se instala como app desde Chrome.
- **Todo local:** no hay servidores ni cuentas.

## Descargar

La última versión está en **Releases** (`MiDeck-Setup.exe`). Al abrirlo, MiDeck enseña una página
de primeros pasos que se marca sola en verde según vas conectando la tablet.

## Cómo está hecho

| Archivo | Qué es |
|---|---|
| `servidor.py` | El programa del PC (Python, sin dependencias web). Servidor HTTP + WebSocket, Spotify (SMTC), mezclador (pycaw), avisos, agenda, tiempo y la conexión USB. |
| `panel.html` | El panel de la tablet (una sola página, sin librerías). Con `#demo` funciona sin PC. |
| `bienvenida.html` | Primeros pasos, con el estado en vivo. |
| `config_inicial.json` | Configuración con la que arranca una instalación nueva. |
| `instalador.iss` | Instalador de Windows (Inno Setup). |
| `.github/workflows/construir.yml` | Fabrica el instalador en GitHub. |
| `web/plantilla.html` | La web: textos en español e inglés, enlaces (Ko-fi, Amazon, contador de visitas). Se edita aquí. |
| `web/construir_web.js` | Fabrica `docs/` a partir de la plantilla: una página por idioma con los textos ya escritos (para Google), `sitemap.xml` y la imagen para compartir. |
| `docs/` | La web publicada (GitHub Pages). No editar a mano: se genera con `node web/construir_web.js`. |

### Probar en desarrollo

```
python servidor.py --demo      # cualquier sistema, datos de prueba
iniciar.bat                    # Windows: instala dependencias y arranca
```

### Publicar una versión nueva

1. Cambia `VERSION` en `servidor.py` y en `web/plantilla.html`, y vuelve a fabricar la web (`node web/construir_web.js`).
2. Crea una etiqueta y súbela: `git tag v2.2 && git push --tags`
3. GitHub Actions fabrica `MiDeck-Setup.exe` y lo publica en Releases.

El enlace de descarga fijo para la web es:
`https://github.com/CesarRdR/mideck/releases/latest/download/MiDeck-Setup.exe`

## Licencia

MiDeck es software libre con licencia [MIT](LICENSE): puedes usarlo, copiarlo y modificarlo gratis, manteniendo el aviso de autoría.

## Marcas

Spotify, Discord, WhatsApp, YouTube y Google Calendar son marcas de sus dueños. MiDeck no está afiliado a ellos.
La herramienta `adb` no se incluye: MiDeck la descarga la primera vez desde el servidor oficial de Google.
