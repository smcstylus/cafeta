<div align="center">

<img src="packaging/cafeta.svg" alt="Cafeta" width="96">

# Cafeta

**A keep-awake switch for the Linux desktop, built in as a GNOME Shell extension or an LXQt panel widget.**

[![Ubuntu](https://img.shields.io/badge/Ubuntu-20.04%E2%80%9326.10-e95420?logo=ubuntu&logoColor=white)](#requirements)
[![GNOME](https://img.shields.io/badge/GNOME_Shell-3.36%E2%80%9351-4a86cf?logo=gnome&logoColor=white)](#gnome)
[![LXQt](https://img.shields.io/badge/LXQt-0.14%E2%80%932.4-0192d0)](#lxqt)
[![License: GPL v3 or later](https://img.shields.io/badge/License-GPLv3%20or%20later-2ea44f)](LICENSE)

[What it does](#what-it-does) · [Requirements](#requirements) · [Install](#install) · [Features](#features) · [Configuration](#configuration)

</div>

---

<a href="media/readme/menu-valendas.png"><img src="media/readme/menu-valendas.png" alt="Cafeta menu in the LXQt Valendas panel theme, four hours selected" width="269"></a> <a href="media/readme/menu-default.png"><img src="media/readme/menu-default.png" alt="Cafeta menu in the plain Qt style, four hours selected" width="291"></a>

<sub>The Cafeta menu with four hours selected: left with the LXQt Valendas panel theme, right in the plain Qt style without a panel theme.</sub>

## What it does

| | |
| --- | --- |
| ☕ **Stay awake**<br>Keeps the screen on and the computer from sleeping for 30 minutes, 1, 2, 4 or 8 hours, or until you stop it. | ✓ **One clear choice**<br>A checkmark shows the active duration; picking another one replaces it. |
| 💤 ⏱ ☕ **State at a glance**<br>The panel icon shows off, timed or indefinite. | 🌍 **Five languages**<br>English, Romanian, Italian, German and French, remembered for your user. |
| 🧩 **Part of the panel**<br>A real GNOME Shell extension or LXQt panel widget: no tray app, no terminal, no Quit entry. | 🔒 **Leaves your settings alone**<br>It only holds a temporary inhibitor; your power settings are never changed. |

## Requirements

- **LXQt:** Ubuntu 20.04, 22.04, 24.04, 26.04 or 26.10 on `amd64`, with the package built for that release.
- **GNOME Shell:** 3.36–44 with the `legacy` package, 45–51 with the `modern` package.
- APT installs everything else the package needs. No Python, script or extra installer is used at run time.

## Install

### Download

Get the packages of the current version from [`dist/`](dist/) in this repository,
or from the [Releases page](https://github.com/smcstylus/cafeta/releases), and
check them in the download folder:

```bash
sha256sum -c SHA256SUMS --ignore-missing
```

Install only the package for your desktop.

### LXQt

Pick the package for your Ubuntu release:

| Ubuntu | LXQt | Package |
| --- | --- | --- |
| 20.04 | 0.14 | `cafeta-lxqt_0.1.0-1+ubuntu20.04_amd64.deb` |
| 22.04 | 0.17 | `cafeta-lxqt_0.1.0-1+ubuntu22.04_amd64.deb` |
| 24.04 | 1.4 | `cafeta-lxqt_0.1.0-1+ubuntu24.04_amd64.deb` |
| 26.04 | 2.3 | `cafeta-lxqt_0.1.0-1+ubuntu26.04_amd64.deb` |
| 26.10 | 2.4 | `cafeta-lxqt_0.1.0-1+ubuntu26.10_amd64.deb` |

```bash
sudo apt install ./cafeta-lxqt_0.1.0-1+ubuntu24.04_amd64.deb
```

Then add the widget: right-click the panel → **Configure Panel** → **Widgets** →
**Add** → **Cafeta**. Move it just before **World Clock** to place it next to the
clock. If Cafeta is not in the list, log out and back in.

### GNOME

```bash
sudo apt install ./cafeta-gnome_0.1.0-1+modern_all.deb     # GNOME 45–51
sudo apt install ./cafeta-gnome_0.1.0-1+legacy_all.deb     # GNOME 3.36–44
```

Log out and back in, then turn on **Cafeta** in **Extensions**, or run:

```bash
gnome-extensions enable keepawake@local
```

If you used an older copy of the extension, move
`~/.local/share/gnome-shell/extensions/keepawake@local` out of that folder first:
it would load instead of the packaged one.

### First run

Click the Cafeta icon in the panel and choose a duration. Cafeta always starts
off after you sign in.

### Update

Install the newer package with the same `sudo apt install ./<package>.deb`
command. On LXQt, remove the widget before updating and add it again afterwards;
on GNOME, log out and back in. Your language stays saved.

## Features

**Durations.** Choose **30 minutes**, **1**, **2**, **4** or **8 hours**, or
**Indefinitely**. The active choice has a `✓`; choosing it again restarts the
countdown, choosing another one replaces it. **Stop / Reset** turns Cafeta off.

**What stays awake.** While Cafeta is on, the screen does not blank or lock by
itself and the computer does not suspend when idle. You can still lock the screen
yourself. A forced suspend, closing the lid or a critically low battery are still
handled by the system.

**Panel icon.** 💤 off, ⏱ timed, ☕ indefinite.

**Language and About.** **Language** switches between EN, RO, IT, DE and FR; the
first choice follows the desktop language, with English as fallback. **About**
shows the version and project information. Menus, notifications and About are
all translated.

## Configuration

Cafeta has no settings besides the language:

| Desktop | Saved in |
| --- | --- |
| GNOME | the extension's GSettings schema, `org.gnome.shell.extensions.cafeta` |
| LXQt | `~/.config/SMCstylus/Cafeta.conf` |

The active timer is not kept across a sign-out or a crash.

## Uninstall

Turn Cafeta off in **Extensions** (GNOME) or remove the widget from the panel
(LXQt) first, then:

```bash
sudo apt remove cafeta-gnome     # GNOME
sudo apt remove cafeta-lxqt      # LXQt
```

The saved language stays; delete `~/.config/SMCstylus/Cafeta.conf` (LXQt) by hand
if you no longer want it.

## Where things are

| What | Path |
|---|---|
| LXQt widget | `/usr/lib/x86_64-linux-gnu/lxqt-panel/libcafeta.so` |
| LXQt widget entry | `/usr/share/lxqt/lxqt-panel/cafeta.desktop` |
| GNOME extension | `/usr/share/gnome-shell/extensions/keepawake@local/` |
| Icon | `/usr/share/icons/hicolor/scalable/apps/cafeta.svg` |

Source layout: `gnome/` (GNOME Shell extension), `lxqt/` (LXQt panel widget, C++
and Qt), `messages.json` (shared translations), `packaging/build.py` (builds the
`.deb` and ZIP packages), `tests/`.

GNOME packages build on any Ubuntu with Python 3, `dpkg-deb` and
`glib-compile-schemas`:

```bash
python3 packaging/build.py --gnome modern
python3 packaging/build.py --gnome legacy
node tests/test_gnome.cjs
```

The LXQt widget is built in the Ubuntu release it targets, with Python 3, CMake,
a C++ compiler, `dpkg-dev`, `binutils` and `qtbase5-dev` (Qt 5) or
`qt6-base-dev` (Qt 6). Only the LXQt panel headers it needs are downloaded, and
their checksums are checked:

```bash
python3 packaging/build.py --lxqt 24.04
python3 tests/run_dbus.py build/lxqt-ubuntu24.04/test-plugin build/lxqt-ubuntu24.04/libcafeta.so --integration
```

## Links

- Repository: <https://github.com/smcstylus/cafeta>
- Changelog: [CHANGELOG.md](CHANGELOG.md)
- Issues: <https://github.com/smcstylus/cafeta/issues>

## License

GPL-3.0-or-later. See [LICENSE](LICENSE), and [NOTICE](NOTICE) for the parts that come from others.

© Mihai Calin Simion · [simion.mihai.calin@gmail.com](mailto:simion.mihai.calin@gmail.com) · [smcstylus.com](https://smcstylus.com) · [github.com/smcstylus](https://github.com/smcstylus)
