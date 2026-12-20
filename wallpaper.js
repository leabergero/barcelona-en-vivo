#!/usr/bin/gjs
// Ventana con el panel web a pantalla completa. La extensión bcn-wallpaper@leandro la manda al fondo del escritorio.
imports.gi.versions.Gtk = '3.0';
imports.gi.versions.WebKit2 = '4.1';
const { Gtk, Gdk, WebKit2 } = imports.gi;

Gtk.init(null);
const win = new Gtk.Window({ title: 'BCN-WALLPAPER' });   // la extensión reconoce la ventana por este título
win.set_decorated(false);
const mon = Gdk.Display.get_default().get_monitor(0).get_geometry();
win.set_default_size(mon.width, mon.height);

const web = new WebKit2.WebView();
web.load_uri('http://localhost:8765/?fondo');
win.add(web);
win.connect('destroy', () => Gtk.main_quit());
win.show_all();
Gtk.main();
