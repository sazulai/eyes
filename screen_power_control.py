#!/usr/bin/env python3
import os
import subprocess
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk


def run_xset(args):
    env = os.environ.copy()
    env.setdefault("DISPLAY", ":0")
    result = subprocess.run(
        ["xset", *args],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return True, "OK"
    err = (result.stderr or result.stdout or "xset command failed").strip()
    return False, err


class ScreenPowerApp(Gtk.Window):
    def __init__(self):
        super().__init__(title="Screen Power Control")
        self.set_border_width(14)
        self.set_default_size(320, 120)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(box)

        self.status = Gtk.Label(label="Choose action")
        box.pack_start(self.status, True, True, 0)

        buttons = Gtk.Box(spacing=10)
        box.pack_start(buttons, True, True, 0)

        on_btn = Gtk.Button(label="Screen ON")
        on_btn.connect("clicked", self.screen_on)
        buttons.pack_start(on_btn, True, True, 0)

        off_btn = Gtk.Button(label="Screen OFF")
        off_btn.connect("clicked", self.screen_off)
        buttons.pack_start(off_btn, True, True, 0)

        self.connect("destroy", Gtk.main_quit)

    def set_status(self, ok, message):
        prefix = "Success:" if ok else "Error:"
        self.status.set_text(f"{prefix} {message}")

    def screen_on(self, *_args):
        ok, msg = run_xset(["dpms", "force", "on"])
        self.set_status(ok, msg)

    def screen_off(self, *_args):
        ok, msg = run_xset(["dpms", "force", "off"])
        self.set_status(ok, msg)


if __name__ == "__main__":
    win = ScreenPowerApp()
    win.show_all()
    Gtk.main()
