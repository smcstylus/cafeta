# Changelog

All notable changes are documented here following Keep a Changelog.

## [0.1.0] - 2026-10-26

### Added
- Native GNOME Shell and LXQt panel extensions.
- Timed and indefinite keep-awake, with the original 💤 / ⏱ / ☕ state icons.
- Exclusive active-duration checkmark, cleared on stop, expiration or disable.
- Persisted English, Romanian, Italian, German and French language selection.
- Localized About dialog with SMCstylus identity and version.
- GNOME modern/legacy .deb and ZIP packages; release-matched LXQt .deb builds
  for Ubuntu 20.04, 22.04, 24.04, 26.04 and 26.10 amd64.
- Native UI, timer, D-Bus resource cleanup, package and real GNOME 46 tests.

### Fixed
- Replaced shared /tmp PID files and Bash timers with owned native inhibitors.
- Prevented stale requests/timers from overriding a newer selection.
- Released inhibitors on extension removal and rolled back failed activation.
- Accounted for Ubuntu multiarch plugin paths and Qt5/Qt6 packaging differences.

### Installation
- Verified Ubuntu 24.04 LXQt installation and placement beside the panel clock.
- Added public package checksums, MIT license, third-party notice and
  installation instructions for GNOME and LXQt.
