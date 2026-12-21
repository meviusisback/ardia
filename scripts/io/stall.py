import dbus, dbus.lowlevel, sys, time, threading
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
bus = dbus.bus.BusConnection(sys.argv[1]); names = sys.argv[2:]
for n in names: bus.request_name(n)
def swallow(_, m):
    if m.get_type() == 1 and m.get_interface() != "org.freedesktop.DBus.Peer" and m.get_destination() in names + [bus.get_unique_name()]:
        print(f"{time.time():.1f} swallowed {m.get_destination()} {m.get_interface()}.{m.get_member()}", flush=True)
        return dbus.lowlevel.HANDLER_RESULT_HANDLED
    return dbus.lowlevel.HANDLER_RESULT_NOT_YET_HANDLED
bus.add_message_filter(swallow); print("ready", flush=True); GLib.MainLoop().run()
