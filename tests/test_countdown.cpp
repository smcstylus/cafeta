// Cafeta – countdown unit test.
//
// @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
// @copyright Copyright (c) 2026 Mihai Calin Simion
// @license   GPL-3.0-or-later, see the LICENSE file
// @link      https://github.com/smcstylus/cafeta
#include "../lxqt/countdown.h"
#include <cstdlib>
#define CHECK(value) do { if (!(value)) std::abort(); } while (0)
int main() {
    Countdown timer;
    CHECK(timer.selected == -1);
    for (int seconds : {1800,3600,7200,14400,28800}) {
        timer.start(seconds,100);
        CHECK(!timer.expired(100+seconds-1));
        CHECK(timer.expired(100+seconds));
        CHECK(timer.minutes(100) == seconds/60);
    }
    timer.start(1800,0);
    timer.start(14400,500);
    CHECK(!timer.expired(1800));
    CHECK(timer.expired(14900));
    timer.start(0,0);
    CHECK(!timer.expired(1e12));
    timer.stop();
    CHECK(timer.selected == -1);
    bool invalid = false;
    try { timer.start(-1,0); } catch (const std::invalid_argument &) { invalid = true; }
    CHECK(invalid);
}
