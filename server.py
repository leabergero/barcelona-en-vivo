#!/usr/bin/env python3
"""Sirve el panel en http://localhost:8765, hace de proxy para Renfe (su API no permite CORS)
y enciende/apaga el fondo de pantalla en vivo (wallpaper.js)."""
import http.server, urllib.request, os, json, subprocess, signal, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PROXIES = {'/proxy/renfe': 'https://gtfsrt.renfe.com/vehicle_positions.json',
           '/proxy/aviones': 'https://opendata.adsb.fi/api/v2/lat/41.39/lon/2.17/dist/27'}   # 27 millas náuticas = 50 km  # solo URLs fijas: no es un proxy abierto
# Barcos (AIS) de Pelyr: la clave vive fuera de la carpeta servida (todo lo de aquí se sirve por http)
PELYR_KEY = os.path.expanduser('~/.config/bcn-panel/pelyr.key')
TMB_KEYS = os.path.expanduser('~/.config/bcn-panel/tmb.json')   # {"tmbAppId": "...", "tmbAppKey": "..."} de developer.tmb.cat
PELYR_URL = 'https://api.pelyr.com/v1/vessels?bbox=1.85,41.1,2.75,41.6'
CACHE = {}   # ruta → {t, body}: el fondo y cualquier pestaña abierta comparten una sola consulta a cada fuente

def cached(path, url, headers, ttl):
    """Pide url como mucho una vez cada ttl s. Si la fuente limita (429) o falla, espera lo que pida y sirve la última copia."""
    c = CACHE.setdefault(path, {'t': 0, 'body': None})
    if time.time() - c['t'] > ttl:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'bcn-panel/1.0', **headers}), timeout=20) as r:
                c['body'], c['t'] = r.read(), time.time()
        except Exception as e:
            ra = e.headers.get('Retry-After', '') if isinstance(e, urllib.error.HTTPError) and e.code == 429 else ''
            wait = int(ra) if ra.isdigit() else 60 if ra != '' or getattr(e, 'code', 0) == 429 else 30
            c['t'] = time.time() - ttl + wait
            if c['body'] is None: raise
    return c['body']
AMB_RT = 'https://www.ambmobilitat.cat/transit/trips-updates/trips.bin'

# --- GTFS-realtime (protobuf) mínimo, sin dependencias: solo los campos que usa el panel ---
def _varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 0x7f) << s; s += 7
        if c < 0x80: return r, i

def _fields(b):
    i, out = 0, []
    while i < len(b):
        k, i = _varint(b, i)
        f, w = k >> 3, k & 7
        if w == 0: v, i = _varint(b, i)
        elif w == 2: n, i = _varint(b, i); v = b[i:i + n]; i += n
        elif w == 1: v = b[i:i + 8]; i += 8
        elif w == 5: v = b[i:i + 4]; i += 4
        else: raise ValueError(f'wire type {w}')
        out.append((f, v))
    return out

def amb_trips(raw):
    """FeedMessage → [{t: trip_id, d: start_date, v: vehículo, u: [[stop_sequence, hora unix], ...]}]"""
    out = []
    for f, ent in _fields(raw):
        if f != 2: continue                                  # FeedMessage.entity
        for f2, tu in _fields(ent):
            if f2 != 3: continue                             # FeedEntity.trip_update
            r = {'t': None, 'd': None, 'v': None, 'u': []}
            for f3, v in _fields(tu):
                if f3 == 1:                                  # TripUpdate.trip
                    td = dict(_fields(v)); r['t'] = td.get(1, b'').decode(); r['d'] = td.get(3, b'').decode()
                elif f3 == 3:                                # TripUpdate.vehicle
                    r['v'] = dict(_fields(v)).get(1, b'').decode() or None
                elif f3 == 2:                                # TripUpdate.stop_time_update
                    su = dict(_fields(v)); ev = su.get(2) or su.get(3)
                    t = ev and dict(_fields(ev)).get(2)
                    if t and 1 in su: r['u'].append([su[1], t])
            out.append(r)
    return out

STATE = os.path.join(HERE, '.fondo-activo')   # si existe, el fondo se enciende al arrancar el servidor
proc = None

def wallpaper_on():
    return proc is not None and proc.poll() is None

def set_wallpaper(on):
    global proc
    if on and not wallpaper_on():
        proc = subprocess.Popen(['gjs', os.path.join(HERE, 'wallpaper.js')])
    elif not on and wallpaper_on():
        proc.terminate()
        proc = None
    if on:
        open(STATE, 'w').close()
    elif os.path.exists(STATE):
        os.remove(STATE)

class H(http.server.SimpleHTTPRequestHandler):
    def send_json(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/wallpaper':
            return self.send_json({'on': wallpaper_on()})
        if self.path == '/claves':   # solo escucha en 127.0.0.1: no sale de tu equipo
            try: return self.send_json(json.load(open(TMB_KEYS)))
            except OSError: return self.send_json({})
        if self.path == '/proxy/amb':
            try:
                with urllib.request.urlopen(AMB_RT, timeout=20) as r:
                    return self.send_json(amb_trips(r.read()))
            except Exception as e:
                return self.send_error(502, str(e))
        if self.path == '/proxy/barcos':
            url, headers, ttl = PELYR_URL, {'Authorization': 'Bearer ' + open(PELYR_KEY).read().strip()}, 60
        elif self.path in PROXIES:
            url, headers, ttl = PROXIES[self.path], {}, 10
        else:
            return super().do_GET()
        try:
            body = cached(self.path, url, headers, ttl)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            self.send_error(502, str(e))

    def do_POST(self):
        # Solo JSON: un formulario de otra web no puede enviarlo sin permiso CORS, así que no pueden activarlo por ti
        if self.path != '/wallpaper' or self.headers.get('Content-Type') != 'application/json':
            return self.send_error(400)
        data = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
        set_wallpaper(bool(data.get('on')))
        self.send_json({'on': wallpaper_on()})

os.chdir(HERE)
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))   # al matar el servidor se ejecuta el finally y se cierra el fondo
if os.path.exists(STATE):
    set_wallpaper(True)
print('Abre http://localhost:8765')
try:
    http.server.ThreadingHTTPServer(('127.0.0.1', 8765), H).serve_forever()
finally:
    if wallpaper_on():
        proc.terminate()
