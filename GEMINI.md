# Eyes Project - Mandates

## Core Principles
- **Visual Fidelity:** Always prioritize realistic eye aesthetics (gradients, textures, reflections).
- **Smooth Motion:** All transitions (movement, blinking, lid states) must be smooth and interpolated.
- **Hardware Interaction:** Maintain the `disable_screen_timeout` logic for kiosk/embedded use cases.

## Technical Standards
- **Graphics:** Use **Cairo** for all custom drawing operations.
- **UI Framework:** Use **GTK 3** (via PyGObject).
- **Communication:** The application must remain controllable via the Unix socket at `/tmp/eyes.sock`.
- **Configuration:** Always respect `.env` variables for animation speeds.

## API Specification
- **Socket:** `/tmp/eyes.sock`
- **Commands:**
  - `m X Y`: Move eyes. `X` (-30 to 30), `Y` (-30 to 30).
  - `c`: Close eyes completely.
  - `o [P] [S]`: Open eyes to `P` percentage (0-100) with optional `S` speed override.
