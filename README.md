# Eyes

A realistic Python + GTK + Cairo application that displays two eyes in fullscreen mode. The eyes feature smooth blinking, natural movement, and a remote control API via Unix sockets.

## Features
- **Realistic Rendering:** Uses Cairo gradients, fiber textures, and layered reflections for life-like eyes.
- **Smooth Animation:** Interpolated movement and lid transitions based on configurable speeds.
- **Random Blinking:** Natural blinking patterns that respect the current eye-open state.
- **Remote API:** Controllable via a Unix socket (`/tmp/eyes.sock`).
- **Kiosk Ready:** Automatically disables screen blanking and DPMS (requires `xset`).

## Prerequisites
- Python 3
- GTK 3 & PyGObject
- Cairo & PyCairo
- `python-dotenv`

```bash
pip install PyGObject pycairo python-dotenv
```

## Getting Started

1. **Configure Environment:** Create a `.env` file (or use defaults):
   ```env
   EYE_SPEED=0.1
   EYE_CLOSE_SPEED=0.15
   EYE_OPEN_SPEED=0.15
   ```

2. **Run the Application:**
   ```bash
   python3 eyes.py
   ```
   *Press `Esc` to quit.*

3. **Run the Controller:**
   ```bash
   python3 client.py
   ```

## Control API
The application listens on `/tmp/eyes.sock`. You can send the following commands:

- **`m X Y`**: Move eyes.
  - `X`: -30 (Left) to 30 (Right)
  - `Y`: -30 (Down) to 30 (Up)
  - *Example: `m 20 20`*
- **`c`**: Close eyes.
- **`o [Percentage] [Speed]`**: Open eyes.
  - `Percentage`: 0 (Closed) to 100 (Fully Open).
  - `Speed`: (Optional) Override the global open speed.
  - *Example: `o 50` (Half-open), `o 100 0.05` (Slow full open)*

## License
MIT
