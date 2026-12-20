import Meta from 'gi://Meta';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Workspace} from 'resource:///org/gnome/shell/ui/workspace.js';
import {WorkspaceThumbnail} from 'resource:///org/gnome/shell/ui/workspaceThumbnail.js';
import {Extension, InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';

const TITLE = 'BCN-WALLPAPER';   // título que pone Barcelona/wallpaper.js
const isWallpaper = w => w?.get_title?.() === TITLE;

export default class BcnWallpaper extends Extension {
    enable() {
        this._wins = new Map();   // ventana de fondo → ids de señales
        this._inj = new InjectionManager();
        // Fuera de Actividades (ventanas y miniaturas) y de Alt+Tab
        for (const proto of [Workspace.prototype, WorkspaceThumbnail.prototype])
            this._inj.overrideMethod(proto, '_isOverviewWindow', orig => function (w) {
                return !isWallpaper(w.meta_window ?? w) && orig.call(this, w);
            });
        this._inj.overrideMethod(Meta.Display.prototype, 'get_tab_list', orig => function (...args) {
            return orig.apply(this, args).filter(w => !isWallpaper(w));
        });
        // Al mapearse una ventana el título ya está puesto
        this._mapId = global.window_manager.connect('map', (_wm, actor) => this._place(actor.meta_window));
        // Si cambian los monitores (conectar/desconectar, cambiar el principal) se recoloca
        this._monId = Main.layoutManager.connect('monitors-changed', () => this._placeAll());
        this._placeAll();
    }

    disable() {
        global.window_manager.disconnect(this._mapId);
        Main.layoutManager.disconnect(this._monId);
        for (const [w, ids] of this._wins) ids.forEach(id => w.disconnect(id));
        this._wins = null;
        this._inj.clear();
        this._inj = null;
    }

    _placeAll() {
        global.get_window_actors().forEach(a => this._place(a.meta_window));
    }

    _place(w) {
        if (!isWallpaper(w))
            return;
        const mon = global.display.get_primary_monitor();   // siempre en el monitor principal
        const g = global.display.get_monitor_geometry(mon);
        w.move_to_monitor(mon);
        w.stick();        // en todos los espacios de trabajo
        w.move_resize_frame(false, g.x, g.y, g.width, g.height);
        w.lower();
        // GNOME 50 no tiene make_below: como hace DING, se vuelve a bajar cada vez que algo la sube
        if (!this._wins.has(w)) {
            this._wins.set(w, [
                w.connect_after('raised', () => w.lower()),
                w.connect('notify::above', () => w.above && w.unmake_above()),
                w.connect('notify::minimized', () => w.minimized && w.unminimize()),   // «mostrar escritorio» no la esconde
                w.connect('unmanaged', () => this._wins.delete(w)),
            ]);
        }
    }
}
