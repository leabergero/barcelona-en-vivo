# Barcelona en vivo

Fondo de pantalla animado para GNOME con Barcelona moviéndose en tiempo real: trenes de Rodalies y FGC, metro, buses, NitBus, aviones, barcos, Bicing, tráfico y calidad del aire, sobre un mapa oscuro girado para que la Gran Via quede horizontal.

También funciona como panel web en `http://localhost:8765`, con una barra lateral de datos y configuración.

![Fondo de pantalla](docs/fondo.jpg)

## Qué muestra

| Capa | Fuente |
|---|---|
| Vías de Rodalies y FGC, líneas de metro | GTFS de Renfe, FGC y TMB |
| Vía de alta velocidad (AVE, Avlo, Ouigo, Iryo) | OpenStreetMap |
| Trenes de Rodalies en vivo | GTFS-RT de Renfe |
| Trenes de FGC en vivo | Dades obertes FGC |
| Metro en vivo, buses, próximas llegadas | API de TMB |
| NitBus | GTFS-RT de AMB |
| Aviones (50 km alrededor) | adsb.fi |
| Barcos con estela | AIS de [Pelyr](https://pelyr.com) (plan gratuito, no comercial) |
| Bicing, cargadores Endolla, tráfico | Open Data BCN / GBFS |
| Calidad del aire | Transparència Catalunya |
| Tiempo | Open-Meteo |

Además tiene:

- **Etiquetas de línea** en los dos extremos de cada línea, en el borde de la pantalla o en la terminal, apiladas al costado de la vía cuando varias la comparten.
- **Foco por línea.** Primer toque en una etiqueta: solo esa línea y sus trenes. Segundo toque: sus combinaciones. Tercero: todo otra vez.
- **Lugares destacados** (Sagrada Família, Torre Glòries, Tibidabo, Park Güell…), Serra de Collserola y localidades de referencia que aparecen al alejar el zoom.
- **Rosa de los vientos** de estilo portulano, orientada al norte real.

Cada capa se puede activar o desactivar en ⚙ Configuración.

| Foco en una línea (R2N) | Segundo toque: combinaciones (L11) |
|---|---|
| ![Foco en R2N](docs/foco-linea.jpg) | ![Combinaciones de L11](docs/foco-combinaciones.jpg) |

![Puerto, barcos y rosa de los vientos](docs/puerto-barcos-rosa.jpg)

![Panel web con barra lateral](docs/panel.jpg)

## Cómo funciona

- `index.html`: el panel (Leaflet + leaflet-rotate), sin build ni dependencias.
- `server.py`: servidor solo en `127.0.0.1:8765`, escrito solo con la biblioteca estándar de Python.
  - Sirve el panel.
  - Hace de proxy hacia las fuentes sin CORS o con clave.
  - Guarda en caché las respuestas y respeta los límites (`429 / Retry-After`).
  - Enciende y apaga el fondo.
- `wallpaper.js`: ventana GTK/WebKit a pantalla completa con el panel en modo `?fondo`.
- `bcn-wallpaper@leandro/`: extensión de GNOME Shell que manda esa ventana al fondo del escritorio y la saca de Alt+Tab y de Actividades.
- `metro.js`, `rail.js`, `nitbus.js`, `av.js`: geometrías de las líneas ya generadas.

## Instalación

Requisitos: GNOME Shell 50, `gjs` con WebKit2GTK 4.1 y Python 3.

```bash
git clone https://github.com/leabergero/barcelona-en-vivo.git
cd barcelona-en-vivo

# Extensión de GNOME
ln -s "$PWD/bcn-wallpaper@leandro" ~/.local/share/gnome-shell/extensions/
gnome-extensions enable bcn-wallpaper@leandro   # puede pedir cerrar sesión

# Claves (fuera del repo)
mkdir -p ~/.config/bcn-panel && chmod 700 ~/.config/bcn-panel
echo '{"tmbAppId": "TU_APP_ID", "tmbAppKey": "TU_APP_KEY"}' > ~/.config/bcn-panel/tmb.json   # https://developer.tmb.cat
echo 'TU_CLAVE_PELYR' > ~/.config/bcn-panel/pelyr.key                                       # https://pelyr.com/free-ais/
chmod 600 ~/.config/bcn-panel/*

python3 server.py
```

Abre `http://localhost:8765` y activa "Usar como fondo de pantalla en vivo" en ⚙ Configuración.

Para que arranque con la sesión, crea `~/.config/autostart/bcn-barcelona.desktop`:

```ini
[Desktop Entry]
Type=Application
Name=Barcelona en vivo (servidor)
Exec=python3 /ruta/a/barcelona-en-vivo/server.py
X-GNOME-Autostart-enabled=true
NoDisplay=true
```

Sin claves, el panel funciona igual, pero sin las capas de TMB (metro en vivo, buses) ni la de barcos.

## Datos y atribuciones

Mapa base © Esri. Vía de alta velocidad © colaboradores de OpenStreetMap (ODbL). Datos de transporte de Renfe, FGC, TMB y AMB como datos abiertos. Barcos: Pelyr (AIS). Aviones: adsb.fi.

## Licencia

Código bajo licencia [MIT](LICENSE). Los datos de terceros (mapa base, OpenStreetMap, transporte, AIS, ADS-B) siguen sus propias licencias y condiciones de uso.
