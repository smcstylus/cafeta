// Cafeta – native GNOME Shell keep-awake extension.
//
// @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
// @copyright Copyright (c) 2026 Mihai Calin Simion
// @license   GPL-3.0-or-later, see the LICENSE file
// @link      https://github.com/smcstylus/cafeta
import St from 'gi://St';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import * as ModalDialog from 'resource:///org/gnome/shell/ui/modalDialog.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const LANGUAGES = [['en', 'EN · English'], ['ro', 'RO · Română'],
    ['it', 'IT · Italiano'], ['de', 'DE · Deutsch'], ['fr', 'FR · Français']];
const DURATIONS = [1800, 3600, 7200, 14400, 28800, 0];

const CafetaIndicator = GObject.registerClass(
class CafetaIndicator extends PanelMenu.Button {
    _init(extension) {
        super._init(0.0, 'Cafeta');
        const [, bytes] = GLib.file_get_contents(`${extension.path}/messages.json`);
        this._messages = JSON.parse(new TextDecoder().decode(bytes));
        this._settings = extension.getSettings();
        this._language = this._settings.get_string('language') || GLib.get_language_names()[0].slice(0, 2);
        if (!this._messages[this._language])
            this._language = 'en';
        this._selected = null;
        this._deadline = null;
        this._connection = null;
        this._serial = 0;
        this._pending = false;
        this._timerId = 0;
        this._watchId = 0;
        this._destroyed = false;
        this._dialog = null;
        this._label = new St.Label({text: '💤', y_align: Clutter.ActorAlign.CENTER,
            style: 'padding: 0 8px; font-size: 16px;'});
        this.add_child(this._label);
        this._status = new PopupMenu.PopupMenuItem('', {reactive: false, can_focus: false});
        this.menu.addMenuItem(this._status);
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._durationItems = new Map();
        for (const seconds of DURATIONS) {
            const item = new PopupMenu.PopupMenuItem('');
            item.connect('activate', () => this._start(seconds));
            this.menu.addMenuItem(item);
            this._durationItems.set(seconds, item);
        }
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._stopItem = new PopupMenu.PopupMenuItem('');
        this._stopItem.connect('activate', () => this._stop());
        this.menu.addMenuItem(this._stopItem);
        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this._languageMenu = new PopupMenu.PopupSubMenuMenuItem('');
        this._languageItems = new Map();
        for (const [code, label] of LANGUAGES) {
            const item = new PopupMenu.PopupMenuItem(label);
            item.connect('activate', () => {
                this._language = code;
                this._settings.set_string('language', code);
                this._translate();
            });
            this._languageMenu.menu.addMenuItem(item);
            this._languageItems.set(code, item);
        }
        this.menu.addMenuItem(this._languageMenu);
        this._aboutItem = new PopupMenu.PopupMenuItem('');
        this._aboutItem.connect('activate', () => this._about());
        this.menu.addMenuItem(this._aboutItem);
        this._translate();
    }

    _text(key, count = '') {
        return this._messages[this._language][key].replace('{count}', String(count));
    }

    _translate() {
        for (const [seconds, item] of this._durationItems) {
            const key = seconds === 0 ? 'indefinite' : seconds === 1800 ? 'minutes'
                : seconds === 3600 ? 'one_hour' : 'hours';
            item.label.set_text(this._text(key, seconds < 3600 ? seconds / 60 : seconds / 3600));
        }
        this._stopItem.label.set_text(this._text('stop'));
        this._languageMenu.label.set_text(this._text('language'));
        this._aboutItem.label.set_text(this._text('about'));
        for (const [code, item] of this._languageItems)
            item.setOrnament(code === this._language ? PopupMenu.Ornament.CHECK : PopupMenu.Ornament.NONE);
        this._refresh();
    }

    _start(seconds) {
        if (!DURATIONS.includes(seconds))
            throw new Error('Unknown duration');
        if (this._connection) {
            this._activate(seconds);
            return;
        }
        const serial = ++this._serial;
        this._pending = true;
        const address = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, null);
        Gio.DBusConnection.new_for_address(address,
            Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION,
            null, null, (_source, result) => {
                let connection;
                try {
                    connection = Gio.DBusConnection.new_for_address_finish(result);
                } catch (error) {
                    this._failed(serial, error);
                    return;
                }
                if (serial !== this._serial || this._destroyed) {
                    connection.close(null, null);
                    return;
                }
                connection.call('org.gnome.SessionManager', '/org/gnome/SessionManager',
                    'org.gnome.SessionManager', 'Inhibit',
                    new GLib.Variant('(susu)', ['com.smcstylus.Cafeta', 0, 'Keep awake', 12]),
                    new GLib.VariantType('(u)'), Gio.DBusCallFlags.NONE, 3000, null,
                    (source, reply) => {
                        try {
                            source.call_finish(reply);
                            if (serial !== this._serial || this._destroyed) {
                                source.close(null, null);
                                return;
                            }
                            this._connection = source;
                            this._watchId = Gio.bus_watch_name_on_connection(source,
                                'org.gnome.SessionManager', Gio.BusNameWatcherFlags.NONE, null,
                                () => {
                                    if (this._connection === source) {
                                        this._stop();
                                        Main.notify('Cafeta', this._text('lost'));
                                    }
                                });
                            source.connect('closed', () => {
                                if (this._connection === source) {
                                    this._stop();
                                    Main.notify('Cafeta', this._text('lost'));
                                }
                            });
                            this._activate(seconds);
                        } catch (error) {
                            source.close(null, null);
                            this._failed(serial, error);
                        }
                    });
            });
        this._stopItem.setSensitive(true);
    }

    _failed(serial, error) {
        if (serial !== this._serial || this._destroyed)
            return;
        logError(error);
        this._pending = false;
        this._refresh();
        Main.notify('Cafeta', this._text('error'));
    }

    _activate(seconds) {
        this._pending = false;
        this._selected = seconds;
        this._deadline = seconds ? GLib.get_monotonic_time() / 1e6 + seconds : null;
        if (!this._timerId) {
            this._timerId = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
                if (this._deadline !== null && GLib.get_monotonic_time() / 1e6 >= this._deadline) {
                    this._timerId = 0;
                    this._stop();
                    Main.notify('Cafeta', this._text('expired'));
                    return GLib.SOURCE_REMOVE;
                }
                this._refresh();
                return GLib.SOURCE_CONTINUE;
            });
        }
        this._refresh();
    }

    _stop() {
        this._serial++;
        this._pending = false;
        if (this._timerId)
            GLib.Source.remove(this._timerId);
        this._timerId = 0;
        if (this._watchId)
            Gio.bus_unwatch_name(this._watchId);
        this._watchId = 0;
        const connection = this._connection;
        this._connection = null;
        if (connection && !connection.is_closed())
            connection.close(null, null);
        this._selected = this._deadline = null;
        if (!this._destroyed)
            this._refresh();
    }

    _refresh() {
        const symbol = this._selected === null ? '💤' : this._selected === 0 ? '☕' : '⏱';
        const minutes = Math.max(0, Math.ceil((this._deadline - GLib.get_monotonic_time() / 1e6) / 60));
        const state = this._selected === null ? this._text('off') : this._selected === 0
            ? this._text('on_indefinite') : this._text('on_timed', minutes);
        this._label.set_text(symbol);
        this._status.label.set_text(state);
        this.accessible_name = `Cafeta — ${state}`;
        this._stopItem.setSensitive(this._selected !== null || this._pending);
        for (const [seconds, item] of this._durationItems)
            item.setOrnament(seconds === this._selected ? PopupMenu.Ornament.CHECK : PopupMenu.Ornament.NONE);
    }

    _about() {
        if (this._dialog)
            this._dialog.destroy();
        this._dialog = new ModalDialog.ModalDialog();
        for (const text of ['☕ Cafeta 0.1.0', this._text('description'), this._text('scope'),
            'Mihai Calin SIMION\nwww.smcstylus.com']) {
            const label = new St.Label({text, style: 'max-width: 480px; margin-bottom: 12px;'});
            label.clutter_text.line_wrap = true;
            this._dialog.contentLayout.add_child(label);
        }
        this._dialog.setButtons([{label: this._text('close'), key: Clutter.KEY_Escape,
            action: () => { this._dialog.destroy(); this._dialog = null; }}]);
        this._dialog.open();
    }

    destroy() {
        this._destroyed = true;
        this._stop();
        if (this._dialog)
            this._dialog.destroy();
        this._dialog = null;
        super.destroy();
    }
});

export default class CafetaExtension extends Extension {
    enable() {
        this._indicator = new CafetaIndicator(this);
        Main.panel.addToStatusArea(this.uuid, this._indicator, 1, 'right');
    }
    disable() {
        if (this._indicator)
            this._indicator.destroy();
        this._indicator = null;
    }
}
