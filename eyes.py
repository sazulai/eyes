import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GLib, GObject
import cairo
import random
import math
import time
import subprocess
import os
import socket
from dotenv import load_dotenv

# Load settings from .env
load_dotenv()
EYE_SPEED = float(os.getenv("EYE_SPEED", "0.1")) 
EYE_CLOSE_SPEED = float(os.getenv("EYE_CLOSE_SPEED", "0.15"))
EYE_OPEN_SPEED = float(os.getenv("EYE_OPEN_SPEED", "0.15"))
SOCKET_PATH = "/tmp/eyes.sock"

def run_xset(args):
    """Run xset safely for the active X display."""
    env = os.environ.copy()
    env.setdefault("DISPLAY", ":0")
    subprocess.run(["xset", *args], check=False, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def disable_screen_timeout():
    """Disable blanking and DPMS so the screen stays on continuously."""
    run_xset(["s", "off"])
    run_xset(["s", "noblank"])
    run_xset(["-dpms"])
    run_xset(["dpms", "0", "0", "0"])


class EyeApp(Gtk.Window):
    def __init__(self):
        super(EyeApp, self).__init__()

        self.set_title("Eyes")
        self.connect("destroy", self.on_cleanup)

        # Make the window fullscreen
        self.fullscreen()

        # Keep display awake for kiosk mode
        disable_screen_timeout()

        # Set background to black using CSS (modern GTK 3 way)
        style_provider = Gtk.CssProvider()
        style_provider.load_from_data(b"window { background-color: black; }")
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            style_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.drawing_area = Gtk.DrawingArea()
        self.drawing_area.connect("draw", self.on_draw)
        self.add(self.drawing_area)

        # Add key event to exit fullscreen/app
        self.connect("key-press-event", self.on_key_press)

        # Lid State
        self.blink_progress = 0.0 # 0.0 (open) to 1.0 (closed)
        self.target_lid_state = 0.0 # 0.0 = Open, 1.0 = Closed
        self.blink_state = "none" # "none", "closing", "opening"
        
        # Eye movement state (Target vs Current)
        self.target_x = 0.0
        self.target_y = 0.0
        self.current_x = 0.0
        self.current_y = 0.0

        # Setup Socket
        self.setup_socket()

        # Schedule first blink
        self.schedule_next_blink()

        # Animation timer: ~60 FPS
        GLib.timeout_add(16, self.on_tick)

        # Eyes configuration
        self.eye_spacing = 500
        self.eye_size = 120

        self.show_all()

    def setup_socket(self):
        if os.path.exists(SOCKET_PATH):
            os.remove(SOCKET_PATH)
        
        self.server_sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server_sock.setblocking(False)
        self.server_sock.bind(SOCKET_PATH)
        self.server_sock.listen(5)
        
        # Watch for new connections
        GLib.io_add_watch(self.server_sock, GLib.IO_IN, self.on_socket_connect)

    def on_socket_connect(self, source, condition):
        conn, addr = self.server_sock.accept()
        conn.setblocking(False)
        GLib.io_add_watch(conn, GLib.IO_IN, self.on_socket_data)
        return True

    def on_socket_data(self, conn, condition):
        if condition & GLib.IO_HUP:
            conn.close()
            return False
            
        try:
            data = conn.recv(1024).decode('utf-8').strip()
            if not data:
                conn.close()
                return False
            
            # API: m X Y, c, o [percentage] [speed]
            parts = data.split()
            if not parts: return True

            cmd = parts[0].lower()
            if cmd == 'm' and len(parts) == 3:
                self.target_x = max(-30, min(30, float(parts[1])))
                self.target_y = -max(-30, min(30, float(parts[2])))
            elif cmd == 'c':
                self.target_lid_state = 1.0
            elif cmd == 'o':
                percentage = 100.0
                if len(parts) >= 2:
                    try:
                        percentage = float(parts[1])
                    except ValueError: pass
                
                self.target_lid_state = max(0.0, min(1.0, (100.0 - percentage) / 100.0))

                if len(parts) >= 3:
                    try:
                        global EYE_OPEN_SPEED
                        EYE_OPEN_SPEED = float(parts[2])
                    except ValueError: pass
                    
        except Exception:
            conn.close()
            return False
        return True

    def on_cleanup(self, widget):
        if os.path.exists(SOCKET_PATH):
            os.remove(SOCKET_PATH)
        Gtk.main_quit()

    def on_key_press(self, widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.on_cleanup(None)
        return True

    def schedule_next_blink(self):
        delay = random.uniform(1000, 6000)
        GLib.timeout_add(int(delay), self.trigger_blink)

    def trigger_blink(self):
        # Only random blink if eyes are not explicitly set to fully closed and not currently blinking
        if self.blink_state == "none" and self.target_lid_state < 1.0:
            self.start_blink()
        self.schedule_next_blink()
        return False

    def start_blink(self):
        self.blink_state = "closing"

    def on_tick(self):
        # 1. Update Lid (Blink or Interpolation)
        if self.blink_state == "closing":
            # Blink closing (down to 1.0)
            dlid = 1.0 - self.blink_progress
            if dlid < 0.01:
                self.blink_progress = 1.0
                self.blink_state = "opening"
            else:
                self.blink_progress += dlid * EYE_CLOSE_SPEED
        elif self.blink_state == "opening":
            # Blink opening (up to target_lid_state)
            dlid = self.target_lid_state - self.blink_progress
            if abs(dlid) < 0.01:
                self.blink_progress = self.target_lid_state
                self.blink_state = "none"
            else:
                self.blink_progress += dlid * EYE_OPEN_SPEED
        else:
            # Interpolate towards target lid state (normal o/c commands)
            dlid = self.target_lid_state - self.blink_progress
            if abs(dlid) < 0.005:
                self.blink_progress = self.target_lid_state
            else:
                speed = EYE_CLOSE_SPEED if dlid > 0 else EYE_OPEN_SPEED
                self.blink_progress += dlid * speed

        # 2. Update Movement (Interpolation)
        dx = self.target_x - self.current_x
        dy = self.target_y - self.current_y
        self.current_x += dx * EYE_SPEED
        self.current_y += dy * EYE_SPEED
        
        self.drawing_area.queue_draw()
        return True

    def draw_eye(self, cr, x, y, size):
        # 1. Sclera
        cr.save()
        cr.translate(x, y)
        cr.scale(1.6, 1.0)
        cr.arc(0, 0, size, 0, 2 * math.pi)
        cr.restore()
        
        radial = cairo.RadialGradient(x, y, size * 0.5, x, y, size * 1.5)
        radial.add_color_stop_rgba(0, 1, 1, 1, 1)
        radial.add_color_stop_rgba(1, 0.85, 0.85, 0.85, 1)
        cr.set_source(radial)
        cr.fill_preserve()
        
        cr.set_source_rgba(0, 0, 0, 0.1)
        cr.set_line_width(2)
        cr.stroke()

        # 2. Iris (Clipped)
        cr.save()
        cr.save()
        cr.translate(x, y)
        cr.scale(1.6, 1.0)
        cr.arc(0, 0, size, 0, 2 * math.pi)
        cr.restore()
        cr.clip()
        
        cr.save()
        mx = self.current_x * (size / 60.0) 
        my = self.current_y * (size / 80.0)
        cr.translate(x + mx, y + my)

        iris_size = size * 0.55
        iris_grad = cairo.RadialGradient(0, 0, 0, 0, 0, iris_size)
        iris_grad.add_color_stop_rgba(0, 0.1, 0.3, 0.5, 1)
        iris_grad.add_color_stop_rgba(0.4, 0.2, 0.5, 0.7, 1)
        iris_grad.add_color_stop_rgba(0.8, 0.1, 0.3, 0.4, 1)
        iris_grad.add_color_stop_rgba(1, 0.0, 0.1, 0.2, 1)
        cr.set_source(iris_grad)
        cr.arc(0, 0, iris_size, 0, 2 * math.pi)
        cr.fill()

        random.seed(42)
        cr.set_line_width(0.7)
        for i in range(120):
            angle = i * (math.pi * 2 / 120)
            length = iris_size * random.uniform(0.6, 1.0)
            cr.set_source_rgba(1, 1, 1, random.uniform(0.01, 0.1))
            cr.move_to(0, 0)
            cr.line_to(math.cos(angle) * length, math.sin(angle) * length)
            cr.stroke()

        cr.set_source_rgb(0, 0, 0)
        cr.arc(0, 0, iris_size * 0.35, 0, 2 * math.pi)
        cr.fill()

        cr.set_source_rgba(1, 1, 1, 0.8)
        cr.arc(-iris_size * 0.3, -iris_size * 0.3, iris_size * 0.12, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.3)
        cr.arc(iris_size * 0.2, iris_size * 0.2, iris_size * 0.08, 0, 2 * math.pi)
        cr.fill()
        
        cr.restore() # End iris movement
        cr.restore() # End sclera clip

        # 3. Lids (Clipped)
        if self.blink_progress > 0:
            cr.save()
            cr.save()
            cr.translate(x, y)
            cr.scale(1.6, 1.0)
            cr.arc(0, 0, size, 0, 2 * math.pi)
            cr.restore()
            cr.clip()

            lid_height = size * 1.5
            top_lid_pos = -lid_height + (lid_height * self.blink_progress)
            bot_lid_pos = lid_height - (lid_height * self.blink_progress)

            cr.set_source_rgb(0.05, 0.05, 0.05)
            cr.rectangle(x - size * 2, y - lid_height, size * 4, lid_height + top_lid_pos)
            cr.fill()
            
            if self.blink_progress < 1.0:
                shadow_grad = cairo.LinearGradient(0, y + top_lid_pos, 0, y + top_lid_pos + 25)
                shadow_grad.add_color_stop_rgba(0, 0, 0, 0, 0.6)
                shadow_grad.add_color_stop_rgba(1, 0, 0, 0, 0)
                cr.set_source(shadow_grad)
                cr.rectangle(x - size * 2, y + top_lid_pos, size * 4, 25)
                cr.fill()

            cr.set_source_rgb(0.05, 0.05, 0.05)
            cr.rectangle(x - size * 2, y + bot_lid_pos, size * 4, lid_height)
            cr.fill()

            cr.restore()

    def on_draw(self, widget, cr):
        width = widget.get_allocated_width()
        height = widget.get_allocated_height()
        cr.set_source_rgb(0, 0, 0)
        cr.paint()
        cx = width / 2
        cy = height / 2
        self.draw_eye(cr, cx - self.eye_spacing/2, cy, self.eye_size)
        self.draw_eye(cr, cx + self.eye_spacing/2, cy, self.eye_size)

if __name__ == "__main__":
    app = EyeApp()
    Gtk.main()
