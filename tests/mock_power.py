#!/usr/bin/python3
# Cafeta – isolated D-Bus power-service fixture.
#
# @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
# @copyright Copyright (c) 2026 Mihai Calin Simion
# @license   GPL-3.0-or-later, see the LICENSE file
# @link      https://github.com/smcstylus/cafeta
"""Isolated D-Bus fixture; never touches the real power/session services."""
import os
from pathlib import Path
import select
import sys

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
names = [dbus.service.BusName(name, bus=bus) for name in (
    'org.freedesktop.login1', 'org.freedesktop.ScreenSaver', 'org.gnome.SessionManager',
    'com.smcstylus.Cafeta.Test')]
fail = ''
writes = []
cookies = {}
next_cookie = 1


class Login(dbus.service.Object):
    @dbus.service.method('org.freedesktop.login1.Manager', in_signature='ssss', out_signature='h')
    def Inhibit(self, what, who, why, mode):
        global fail
        if fail == 'sleep':
            fail = ''
            raise dbus.exceptions.DBusException('Denied', name='org.freedesktop.DBus.Error.AccessDenied')
        assert what == 'idle:sleep' and who == 'Cafeta' and mode == 'block'
        read, write = os.pipe()
        writes.append(write)
        result = dbus.types.UnixFd(read)
        os.close(read)
        return result


def new_cookie(sender):
    global next_cookie, fail
    if fail == 'screen':
        fail = ''
        raise dbus.exceptions.DBusException('Denied', name='org.freedesktop.DBus.Error.AccessDenied')
    value = next_cookie
    next_cookie += 1
    cookies[value] = sender
    return value


class Screen(dbus.service.Object):
    @dbus.service.method('org.freedesktop.ScreenSaver', in_signature='ss', out_signature='u', sender_keyword='sender')
    def Inhibit(self, who, why, sender):
        return new_cookie(sender)

    @dbus.service.method('org.freedesktop.ScreenSaver', in_signature='u', out_signature='')
    def UnInhibit(self, cookie):
        cookies.pop(cookie, None)


class Gnome(dbus.service.Object):
    @dbus.service.method('org.gnome.SessionManager', in_signature='susu', out_signature='u', sender_keyword='sender')
    def Inhibit(self, who, window, why, flags, sender):
        assert flags == 12
        return new_cookie(sender)

    @dbus.service.method('org.gnome.SessionManager', in_signature='u', out_signature='')
    def Uninhibit(self, cookie):
        cookies.pop(cookie, None)


class Control(dbus.service.Object):
    @dbus.service.method('com.smcstylus.Cafeta.Test', in_signature='s', out_signature='')
    def FailNext(self, value):
        global fail
        fail = str(value)

    @dbus.service.method('com.smcstylus.Cafeta.Test', in_signature='', out_signature='uu')
    def State(self):
        for fd in writes[:]:
            poll = select.poll()
            poll.register(fd, select.POLLERR)
            if poll.poll(0):
                writes.remove(fd)
                os.close(fd)
        return len(writes), len(cookies)


def owner_changed(name, old, new):
    if not new:
        for cookie, owner in list(cookies.items()):
            if owner == name:
                cookies.pop(cookie)


objects = [Login(bus, '/org/freedesktop/login1'), Screen(bus, '/ScreenSaver'),
           Gnome(bus, '/org/gnome/SessionManager'), Control(bus, '/test')]
bus.add_signal_receiver(owner_changed, signal_name='NameOwnerChanged', dbus_interface='org.freedesktop.DBus')
Path(sys.argv[1]).touch()
GLib.MainLoop().run()
