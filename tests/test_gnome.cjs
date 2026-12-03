// Cafeta – GNOME extension lifecycle test.
//
// @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
// @copyright Copyright (c) 2026 Mihai Calin Simion
// @license   GPL-3.0-or-later, see the LICENSE file
// @link      https://github.com/smcstylus/cafeta
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const messages = JSON.parse(fs.readFileSync(path.join(root, 'messages.json')));
let now = 100;
let nextId = 1;
let callbacks = [];
const timers = new Map();
const watchers = new Map();
const connections = [];
const notifications = [];
let fail = false;

class Label {
    constructor({text = ''} = {}) { this.text = text; this.clutter_text = {}; }
    set_text(text) { this.text = text; }
}
class Menu { constructor() { this.items = []; } addMenuItem(item) { this.items.push(item); } }
class Item {
    constructor(text) { this.label = new Label({text}); this.menu = new Menu(); }
    connect(name, fn) { this[name] = fn; }
    setOrnament(value) { this.ornament = value; }
    setSensitive(value) { this.sensitive = value; }
}
class Button {
    _init() { this.menu = new Menu(); }
    add_child() {}
    destroy() { this.destroyed = true; }
}
class Dialog {
    constructor() { this.contentLayout = {add_child() {}}; }
    setButtons(buttons) { this.buttons = buttons; }
    open() { this.opened = true; }
    destroy() { this.destroyed = true; }
}
function connection() {
    const conn = {
        closed: false, signals: {},
        call(name, object, iface, method, parameters, type, flags, timeout, cancellable, cb) {
            assert.equal(method, 'Inhibit');
            assert.equal(parameters.value[3], 12);
            callbacks.push(() => cb(conn, {}));
        },
        call_finish() { if (fail) throw Error('inhibition denied'); },
        close() { this.closed = true; },
        is_closed() { return this.closed; },
        connect(name, fn) { this.signals[name] = fn; },
    };
    connections.push(conn);
    return conn;
}
const context = {
    St: {Label},
    GLib: {
        file_get_contents() { return [true, Buffer.from(JSON.stringify(messages))]; },
        get_language_names() { return ['ro_RO']; },
        get_monotonic_time() { return now * 1e6; },
        timeout_add_seconds(priority, seconds, fn) { const id = nextId++; timers.set(id, fn); return id; },
        Source: {remove(id) { timers.delete(id); }},
        Variant: class { constructor(signature, value) { this.value = value; } },
        VariantType: class {}, SOURCE_REMOVE: false, SOURCE_CONTINUE: true,
    },
    Gio: {
        dbus_address_get_for_bus_sync() { return 'test'; },
        BusType: {SESSION: 0}, DBusConnectionFlags: {}, DBusCallFlags: {}, BusNameWatcherFlags: {},
        DBusConnection: {
            new_for_address(address, flags, observer, cancellable, cb) { callbacks.push(() => cb(null, connection())); },
            new_for_address_finish(result) { return result; },
        },
        bus_watch_name_on_connection(conn, name, flags, appeared, vanished) {
            const id = nextId++; watchers.set(id, vanished); return id;
        },
        bus_unwatch_name(id) { watchers.delete(id); },
    },
    GObject: {registerClass(cls) { return class extends cls { constructor(...args) { super(); this._init(...args); } }; }},
    Clutter: {ActorAlign: {}, KEY_Escape: 27},
    Main: {notify(...args) { notifications.push(args); }, panel: {addToStatusArea() {}}},
    PanelMenu: {Button}, PopupMenu: {PopupMenuItem: Item, PopupSubMenuMenuItem: Item, PopupSeparatorMenuItem: Item,
        Ornament: {CHECK: 1, NONE: 0}},
    ModalDialog: {ModalDialog: Dialog}, Extension: class {}, TextDecoder, logError() {},
};
context.imports = {gi: {St:context.St, Gio:context.Gio, GLib:context.GLib, GObject:context.GObject, Clutter:context.Clutter},
    ui: {main:context.Main, panelMenu:context.PanelMenu, popupMenu:context.PopupMenu, modalDialog:context.ModalDialog},
    byteArray: {toString(bytes) { return Buffer.from(bytes).toString(); }},
    misc: {extensionUtils: {getCurrentExtension() { return {path:root}; }, getSettings() { return {}; }}}};
const rawSource = process.argv[2] ? require('node:child_process').execFileSync('unzip', ['-p', process.argv[2], 'extension.js'], {encoding:'utf8'})
    : fs.readFileSync(path.join(root, 'gnome/extension.js'), 'utf8');
const source = rawSource
    .replace(/^import .*;\n/gm, '').replace('export default class', 'class');
vm.createContext(context);
vm.runInContext(source + '\nglobalThis.Indicator = CafetaIndicator;', context);
if (context.init) {
    const legacy = context.init({uuid:'keepawake@local'});
    assert.equal(legacy.uuid,'keepawake@local');
    assert.equal(legacy.path,root);
    assert.equal(typeof legacy.getSettings,'function');
}
let stored = '';
const extension = {path: root, getSettings() { return {get_string() { return stored; }, set_string(key, value) { stored = value; }}; }};
function flush() { while (callbacks.length) callbacks.shift()(); }
function checked(indicator) { return [...indicator._durationItems].filter(([, i]) => i.ornament === 1).map(([s]) => s); }
function tick() { for (const [id, fn] of [...timers]) if (!fn()) timers.delete(id); }

const indicator = new context.Indicator(extension);
assert.deepEqual(checked(indicator), []);
for (const seconds of [1800, 3600, 7200, 14400, 28800, 0]) {
    indicator._durationItems.get(seconds).activate(); flush();
    assert.deepEqual(checked(indicator), [seconds]);
}
assert.equal(connections.length, 1, 'reselection reuses one inhibitor');
assert.equal(indicator._label.text, '☕');
for (const [language, item] of indicator._languageItems) {
    item.activate();
    assert.equal(stored, language);
    assert.equal(indicator._aboutItem.label.text, messages[language].about);
    assert.deepEqual(checked(indicator), [0]);
    indicator._aboutItem.activate();
    assert.equal(indicator._dialog.buttons[0].label, messages[language].close);
    indicator._dialog.buttons[0].action();
}
indicator._start(1800); now += 100; indicator._start(14400);
now += 1800; tick(); assert.deepEqual(checked(indicator), [14400]);
now += 14400; tick(); assert.deepEqual(checked(indicator), []);
assert.equal(connections[0].closed, true);
assert.equal(timers.size, 0);
assert.equal(watchers.size, 0);

// Cancel during connection creation and after the Inhibit request was sent.
indicator._start(3600); indicator._languageItems.get('ro').activate();
assert.equal(indicator._stopItem.sensitive, true);
indicator._stop(); flush(); assert.equal(connections.at(-1).closed, true);
indicator._start(3600); callbacks.shift()(); indicator._stop(); flush();
assert.equal(connections.at(-1).closed, true);
assert.deepEqual(checked(indicator), []);

// The last request wins even if earlier requests finish later.
indicator._start(3600); indicator._start(14400); flush();
assert.deepEqual(checked(indicator), [14400]);
assert.equal(connections.at(-2).closed, true);
watchers.values().next().value();
assert.deepEqual(checked(indicator), []);
assert.equal(connections.at(-1).closed, true);

fail = true; indicator._start(3600); flush(); fail = false;
assert.deepEqual(checked(indicator), []);
assert.equal(connections.at(-1).closed, true);
assert.equal(indicator._stopItem.sensitive, false);
indicator._start(0); flush(); indicator._about(); indicator.destroy();
assert.equal(connections.at(-1).closed, true);
assert.equal(timers.size, 0); assert.equal(watchers.size, 0);
const pending = new context.Indicator(extension);
pending._start(3600); callbacks.shift()(); pending.destroy(); flush();
assert.equal(connections.at(-1).closed, true);
assert.ok(connections.every(c => c.closed));
for (const language of Object.keys(messages)) {
    assert.deepEqual(Object.keys(messages[language]).sort(), Object.keys(messages.en).sort());
    for (const key of Object.keys(messages.en))
        assert.deepEqual(messages[language][key].match(/\{[^}]+\}/g), messages.en[key].match(/\{[^}]+\}/g));
}
console.log('PASS: GNOME selection, timer replacement/expiration, five languages, About, failed/pending/stale requests, service loss and disable cleanup');
