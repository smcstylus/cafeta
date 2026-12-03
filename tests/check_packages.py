#!/usr/bin/python3
# Cafeta – release package consistency audit.
#
# @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
# @copyright Copyright (c) 2026 Mihai Calin Simion
# @license   GPL-3.0-or-later, see the LICENSE file
# @link      https://github.com/smcstylus/cafeta
"""Audit final payloads against sources and native build outputs, without installation."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def field(package, key):
    return command('dpkg-deb', '-f', str(package), key)


packages = sorted(DIST.glob('*.deb'))
assert len(packages) == 7, packages
checksums = {
    name: digest
    for digest, name in (line.split(None, 1) for line in (DIST / 'SHA256SUMS').read_text().splitlines())
}
for package in packages:
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    assert checksums[package.name] == digest
    name = field(package, 'Package')
    with tempfile.TemporaryDirectory(prefix='cafeta-audit-') as temporary:
        extracted = Path(temporary) / 'package'
        subprocess.run(['dpkg-deb', '-x', str(package), str(extracted)], check=True)
        doc = extracted / 'usr/share/doc' / name
        assert (doc / 'README.md').read_bytes() == (ROOT / 'README.md').read_bytes()
        assert (doc / 'copyright').read_bytes() == (ROOT / 'packaging/copyright').read_bytes()
        if name == 'cafeta-gnome':
            extension = extracted / 'usr/share/gnome-shell/extensions/keepawake@local'
            metadata = json.loads((extension / 'metadata.json').read_text())
            assert metadata['uuid'] == 'keepawake@local'
            assert (extension / 'messages.json').read_bytes() == (ROOT / 'messages.json').read_bytes()
            source = (extension / 'extension.js').read_text()
            variant = 'modern' if 'modern' in package.name else 'legacy'
            if variant == 'modern':
                assert source == (ROOT / 'gnome/extension.js').read_text()
                assert metadata['shell-version'] == [str(v) for v in range(45, 52)]
            else:
                assert 'export default' not in source and '\nimport ' not in source
                assert 'function init(metadata)' in source and '42' in metadata['shell-version']
            assert (extension / 'schemas/gschemas.compiled').is_file()
            with zipfile.ZipFile(DIST / ('cafeta-gnome-' + variant + '.zip')) as archive:
                assert archive.read('extension.js').decode() == source
            assert field(package, 'Architecture') == 'all'
        else:
            assert name == 'cafeta-lxqt'
            release = package.name.split('+ubuntu')[1].split('_')[0]
            library = extracted / 'usr/lib/x86_64-linux-gnu/lxqt-panel/libcafeta.so'
            assert library.is_file(), package
            built = ROOT / ('build/lxqt-ubuntu' + release) / 'libcafeta.so'
            for section in ('.text', '.rodata'):
                contents = []
                for index, binary in enumerate((library, built)):
                    output = Path(temporary) / ('section' + str(index))
                    subprocess.run(['objcopy', '--dump-section', section + '=' + str(output),
                                    str(binary), str(Path(temporary)/('elf' + str(index)))], check=True)
                    contents.append(output.read_bytes())
                assert contents[0] == contents[1], (package, section, 'stale binary')
            desktop = extracted / 'usr/share/lxqt/lxqt-panel/cafeta.desktop'
            assert desktop.read_bytes() == (ROOT / 'lxqt/cafeta.desktop').read_bytes()
            assert field(package, 'Architecture') == 'amd64'
            assert 'lxqt-panel (<<' in field(package, 'Depends')
        payload = command('dpkg-deb', '-c', str(package))
        assert all('root/root' in line for line in payload.splitlines())
        assert '.env' not in payload and 'node_modules' not in payload
    print('PASS', package.name)
assert 'quit' not in json.loads((ROOT / 'messages.json').read_text())['en']
artifacts = sorted(list(DIST.glob('*.deb')) + list(DIST.glob('cafeta-gnome-*.zip')))
expected = ''.join('{}  {}\n'.format(
    hashlib.sha256(p.read_bytes()).hexdigest(), p.name) for p in artifacts)
assert (DIST / 'SHA256SUMS').read_text() == expected
print('PASS: seven native packages, matching code/translations, architecture/dependency bounds and nine checksums')
