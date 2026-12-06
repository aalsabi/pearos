import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as Util from 'resource:///org/gnome/shell/misc/util.js';

export default class PearOSDesktop extends Extension {
    enable() {
        this._button = new PanelMenu.Button(0.0, 'PearOS');
        this._button.add_child(new St.Icon({icon_name: 'pearos', style_class: 'system-status-icon'}));
        this._button.menu.addAction('About PearOS', () => Util.spawn(['gnome-control-center', 'info-overview']));
        this._button.menu.addAction('Settings', () => Util.spawn(['gnome-control-center']));
        Main.panel.addToStatusArea(this.uuid, this._button, 0, 'left');
        Main.panel.add_style_class_name('pearos-panel');
    }
    disable() {
        Main.panel.remove_style_class_name('pearos-panel');
        this._button?.destroy();
        this._button = null;
    }
}
