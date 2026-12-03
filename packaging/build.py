#!/usr/bin/python3
# Cafeta – native GNOME and LXQt package builder.
#
# @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
# @copyright Copyright (c) 2026 Mihai Calin Simion
# @license   GPL-3.0-or-later, see the LICENSE file
# @link      https://github.com/smcstylus/cafeta
"""Build native GNOME or LXQt packages without installing anything on the host."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent.parent
VERSION = '0.1.0'
TARGETS = {
    '20.04': ('0.14.1', 5, '0.15'),
    '22.04': ('0.17.1', 5, '0.18'),
    '24.04': ('1.4.0', 5, '1.5'),
    '26.04': ('2.3.2', 6, '2.4'),
    '26.10': ('2.4.1', 6, '2.5'),
}


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def headers(version):
    destination = ROOT / 'build/headers' / version
    destination.mkdir(parents=True, exist_ok=True)
    lock = json.loads((ROOT / 'packaging/lxqt-headers.json').read_text())[version]
    for name, digest in lock.items():
        path = destination / name
        if not path.exists():
            url = 'https://raw.githubusercontent.com/lxqt/lxqt-panel/{}/panel/{}'.format(version, name)
            path.write_bytes(urllib.request.urlopen(url, timeout=30).read())
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise RuntimeError('Header checksum mismatch: ' + str(path))
    return destination


def gnome_files(destination, variant):
    shutil.copytree(ROOT / 'gnome', destination)
    shutil.copyfile(ROOT / 'messages.json', destination / 'messages.json')
    if variant == 'legacy':
        source = (destination / 'extension.js').read_text()
        source = re.sub(r'^import .*;\n', '', source, flags=re.MULTILINE)
        source = source.replace('new TextDecoder().decode(bytes)', 'imports.byteArray.toString(bytes)')
        source = source.replace('export default class CafetaExtension extends Extension', 'class CafetaExtension')
        source = '''const {St, Gio, GLib, GObject, Clutter} = imports.gi;
const {main: Main, panelMenu: PanelMenu, popupMenu: PopupMenu, modalDialog: ModalDialog} = imports.ui;
const ExtensionUtils = imports.misc.extensionUtils;
''' + source + '''
function init(metadata) {
    const extension = new CafetaExtension();
    extension.uuid = metadata.uuid;
    extension.path = ExtensionUtils.getCurrentExtension().path;
    extension.getSettings = () => ExtensionUtils.getSettings('org.gnome.shell.extensions.cafeta');
    return extension;
}
'''
        (destination / 'extension.js').write_text(source)
        metadata = json.loads((destination / 'metadata.json').read_text())
        metadata['shell-version'] = ['3.36', '3.38', '40', '41', '42', '43', '44']
        (destination / 'metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
    run('glib-compile-schemas', '--strict', str(destination / 'schemas'))


def package_files(package, name, version, architecture, depends, description, output):
    doc = package / ('usr/share/doc/' + name)
    doc.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / 'README.md', doc / 'README.md')
    shutil.copyfile(ROOT / 'packaging/copyright', doc / 'copyright')
    changelog = '{} ({}) unstable; urgency=medium\n\n  * Native Cafeta extension.\n\n -- Mihai Calin SIMION <simion.mihai.calin@gmail.com>  Mon, 26 Oct 2026 15:00:00 +0200\n'.format(name, version)
    (doc / 'changelog.Debian.gz').write_bytes(gzip.compress(changelog.encode(), mtime=0))
    control = package / 'DEBIAN'
    control.mkdir()
    size = sum(p.stat().st_size for p in package.rglob('*') if p.is_file())
    (control / 'control').write_text('''Package: {name}
Version: {version}
Section: x11
Priority: optional
Architecture: {architecture}
Maintainer: Mihai Calin SIMION <simion.mihai.calin@gmail.com>
Installed-Size: {size}
Depends: {depends}
Homepage: https://www.smcstylus.com
Description: {description}
 Keep awake for a selected duration or indefinitely. Includes a checkmark,
 three state icons, five languages and an About dialog. Native panel
 extension; enable or remove it through the desktop's extension settings.
'''.format(name=name, version=version, architecture=architecture, size=(size + 1023) // 1024,
           depends=depends, description=description))
    (control / 'md5sums').write_text(''.join(
        '{}  {}\n'.format(hashlib.md5(p.read_bytes()).hexdigest(), p.relative_to(package))
        for p in sorted((package / 'usr').rglob('*')) if p.is_file()))
    epoch = int(os.environ.get('SOURCE_DATE_EPOCH', '1793019600'))
    for path in sorted(package.rglob('*'), reverse=True):
        path.chmod(0o755 if path.is_dir() else 0o644)
        os.utime(path, (epoch, epoch))
    package.chmod(0o755)
    os.utime(package, (epoch, epoch))
    artifact = output / '{}_{}_{}.deb'.format(name, version, architecture)
    run('dpkg-deb', '--root-owner-group', '-Zgzip', '--build', str(package), str(artifact),
        env=dict(os.environ, SOURCE_DATE_EPOCH=str(epoch)))
    print(artifact)


def write_checksums(output):
    artifacts = sorted(list(output.glob('*.deb')) + list(output.glob('cafeta-gnome-*.zip')))
    (output / 'SHA256SUMS').write_text(''.join(
        '{}  {}\n'.format(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
        for path in artifacts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--gnome', choices=['modern', 'legacy'])
    group.add_argument('--lxqt', choices=TARGETS, metavar='UBUNTU_VERSION')
    args = parser.parse_args()
    output = ROOT / 'dist'
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cafeta-native-') as temporary:
        package = Path(temporary) / 'package'
        package.mkdir()
        if args.gnome:
            extension = package / 'usr/share/gnome-shell/extensions/keepawake@local'
            gnome_files(extension, args.gnome)
            archive = output / ('cafeta-gnome-' + args.gnome + '.zip')
            with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for file in sorted(extension.rglob('*')):
                    if file.is_file():
                        info = zipfile.ZipInfo(str(file.relative_to(extension)), (2026, 10, 26, 12, 0, 0))
                        info.compress_type = zipfile.ZIP_DEFLATED
                        info.external_attr = 0o644 << 16
                        zip_file.writestr(info, file.read_bytes())
            bounds = 'gnome-shell (>= 45), gnome-shell (<< 52)' if args.gnome == 'modern' else 'gnome-shell (>= 3.36), gnome-shell (<< 45)'
            package_files(package, 'cafeta-gnome', VERSION + '-1+' + args.gnome, 'all',
                          bounds + ', gnome-session-bin, fonts-noto-color-emoji',
                          'Cafeta native GNOME Shell extension', output)
        else:
            panel, qt, upper = TARGETS[args.lxqt]
            # Build in the target release so libc and Qt dependencies match that Ubuntu.
            os_release = dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines() if '=' in line)
            if os_release.get('ID', '').strip('"') != 'ubuntu' or os_release.get('VERSION_ID', '').strip('"') != args.lxqt:
                raise RuntimeError('Run this LXQt build inside Ubuntu ' + args.lxqt)
            build = ROOT / 'build' / ('lxqt-ubuntu' + args.lxqt)
            multiarch = run('dpkg-architecture', '-qDEB_HOST_MULTIARCH', capture_output=True, text=True).stdout.strip()
            run('cmake', '-S', str(ROOT / 'lxqt'), '-B', str(build), '-DCMAKE_BUILD_TYPE=Release',
                '-DQT_MAJOR=' + str(qt), '-DPANEL_HEADERS=' + str(headers(panel)),
                '-DCMAKE_INSTALL_PREFIX=/usr', '-DCMAKE_INSTALL_LIBDIR=lib/' + multiarch)
            run('cmake', '--build', str(build), '-j2')
            run('ctest', '--test-dir', str(build), '--output-on-failure')
            run('cmake', '--install', str(build), '--prefix', '/usr', env=dict(os.environ, DESTDIR=str(package)))
            library = package / ('usr/lib/' + multiarch + '/lxqt-panel/libcafeta.so')
            run('strip', '--strip-unneeded', str(library))
            icon = package / 'usr/share/icons/hicolor/scalable/apps/cafeta.svg'
            icon.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / 'packaging/cafeta.svg', icon)
            debian = Path(temporary) / 'debian'
            debian.mkdir()
            (debian / 'control').write_text('Source: cafeta\nSection: x11\nPriority: optional\nMaintainer: Mihai Calin SIMION <simion.mihai.calin@gmail.com>\n\nPackage: cafeta-lxqt\nArchitecture: any\nDescription: Native keep-awake extension\n')
            result = run('dpkg-shlibdeps', '-O', '-e' + str(library),
                         cwd=temporary, capture_output=True, text=True).stdout.strip()
            shlibs = result.split('=', 1)[1]
            architecture = run('dpkg', '--print-architecture', capture_output=True, text=True).stdout.strip()
            package_files(package, 'cafeta-lxqt', VERSION + '-1+ubuntu' + args.lxqt, architecture,
                          '{}, lxqt-panel (>= {}), lxqt-panel (<< {}), fonts-noto-color-emoji, systemd'.format(shlibs, panel, upper),
                          'Cafeta native LXQt panel widget', output)
    write_checksums(output)


if __name__ == '__main__':
    main()
