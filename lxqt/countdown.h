// Cafeta – monotonic countdown state for the LXQt widget.
//
// @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
// @copyright Copyright (c) 2026 Mihai Calin Simion
// @license   GPL-3.0-or-later, see the LICENSE file
// @link      https://github.com/smcstylus/cafeta
#pragma once
#include <algorithm>
#include <cmath>
#include <stdexcept>

struct Countdown {
    int selected = -1;
    double deadline = 0;
    void start(int seconds, double now) {
        if (seconds != 0 && seconds != 1800 && seconds != 3600 &&
            seconds != 7200 && seconds != 14400 && seconds != 28800)
            throw std::invalid_argument("Unknown duration");
        selected = seconds;
        deadline = seconds ? now + seconds : 0;
    }
    void stop() { selected = -1; deadline = 0; }
    bool expired(double now) const { return selected > 0 && now >= deadline; }
    int minutes(double now) const { return std::max(0, int(std::ceil((deadline - now) / 60))); }
};
