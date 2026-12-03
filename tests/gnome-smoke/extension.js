// Cafeta – headless GNOME smoke-test extension.
//
// @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
// @copyright Copyright (c) 2026 Mihai Calin Simion
// @license   GPL-3.0-or-later, see the LICENSE file
// @link      https://github.com/smcstylus/cafeta
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

function check(value, reason) { if (!value) throw new Error(reason); }

export default class Smoke extends Extension {
    enable() {
        let phase = 0;
        let attempts = 0;
        this.timer = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
            try {
                const indicator = Main.panel.statusArea['keepawake@local'];
                if (!indicator) {
                    check(++attempts < 20, 'Cafeta indicator did not load');
                    return GLib.SOURCE_CONTINUE;
                }
                if (phase === 0) {
                    check(indicator._label.text === '💤', 'initial icon');
                    indicator._start(3600);
                } else if (phase === 1) {
                    check(indicator._selected === 3600, 'real GJS D-Bus activation');
                    for (const seconds of [1800,3600,7200,14400,28800,0]) {
                        indicator._durationItems.get(seconds).emit('activate', null);
                        check(indicator._selected === seconds, 'duration switch');
                        check(indicator._durationItems.get(seconds)._ornament === PopupMenu.Ornament.CHECK, 'native checkmark');
                    }
                    for (const [code, label] of [['en','About'],['ro','Despre'],['it','Informazioni'],['de','Über Cafeta'],['fr','À propos']]) {
                        indicator._languageItems.get(code).emit('activate', null);
                        check(indicator._aboutItem.label.text === label, 'translation ' + code);
                        indicator._about();
                        check(indicator._dialog, 'native About');
                        indicator._dialog.destroy();
                        indicator._dialog = null;
                    }
                    indicator._start(14400);
                    indicator._deadline = GLib.get_monotonic_time() / 1e6 - 1;
                } else if (phase === 3) {
                    check(indicator._selected === null, 'timer expiration');
                    check(indicator._timerId === 0, 'timer cleanup');
                    indicator._start(0);
                } else if (phase === 4) {
                    check(indicator._selected === 0, 'indefinite activation');
                    check(indicator._label.text === '☕', 'indefinite icon');
                    GLib.file_set_contents(GLib.getenv('CAFETA_TEST_RESULT'), 'ready-disable');
                    this.timer = 0;
                    return GLib.SOURCE_REMOVE;
                }
                phase++;
                return GLib.SOURCE_CONTINUE;
            } catch (error) {
                GLib.file_set_contents(GLib.getenv('CAFETA_TEST_RESULT'), 'FAIL: ' + error + '\n' + error.stack);
                this.timer = 0;
                return GLib.SOURCE_REMOVE;
            }
        });
    }
    disable() {
        if (this.timer) GLib.Source.remove(this.timer);
        this.timer = 0;
    }
}
