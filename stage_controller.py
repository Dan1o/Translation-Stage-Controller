"""
Translation Stage Controller — Python Host Program

Controls a 2-axis linear actuator stage via serial commands to an Arduino.
Uses WASD keys for directional control, +/- for speed, Escape for emergency stop.
Displays a live GUI showing current direction and speed.

Dependencies:
    pip install pyserial pynput
"""

import threading
import tkinter as tk
import serial
import serial.tools.list_ports
from pynput import keyboard


# ---------------------------------------------------------------------------
# Serial helpers
# ---------------------------------------------------------------------------

def find_arduino_port():
    """Auto-detect the Arduino serial port."""
    ports = serial.tools.list_ports.comports()
    # First pass: look for known Arduino / USB-serial chip identifiers
    for p in ports:
        desc = (p.description or "").lower()
        hwid = (p.hwid or "").lower()
        combined = desc + " " + hwid
        if any(tag in combined for tag in ("arduino", "ch340", "cp210")):
            return p.device
    # Fallback: return the first available port
    if ports:
        return ports[0].device
    return None


# ---------------------------------------------------------------------------
# Shared state (read by GUI, written by keyboard listener)
# ---------------------------------------------------------------------------

class StageState:
    def __init__(self):
        self.lock = threading.Lock()
        self.active_keys: set[str] = set()   # currently held WASD keys
        self.step_delay: int = 3000           # µs, mirrors Arduino default
        self.estop_flash: bool = False        # True briefly after e-stop
        self.connected: bool = False
        self.port_name: str = ""

    # Thread-safe helpers
    def set_estop(self):
        with self.lock:
            self.active_keys.clear()
            self.estop_flash = True

    def consume_estop_flash(self) -> bool:
        with self.lock:
            val = self.estop_flash
            self.estop_flash = False
            return val


state = StageState()


# ---------------------------------------------------------------------------
# Serial connection
# ---------------------------------------------------------------------------

def open_serial() -> serial.Serial | None:
    port = find_arduino_port()
    if port is None:
        print("ERROR: No serial port found. Is the Arduino connected?")
        return None
    print(f"Connecting to {port} …")
    try:
        ser = serial.Serial(port, 9600, timeout=1)
        state.connected = True
        state.port_name = port
        print(f"Connected to {port}")
        return ser
    except serial.SerialException as e:
        print(f"ERROR: Could not open {port}: {e}")
        return None


ser = open_serial()


def send(byte_char: str):
    """Send a single ASCII byte to the Arduino."""
    if ser and ser.is_open:
        try:
            ser.write(byte_char.encode("ascii"))
        except serial.SerialException:
            pass


# ---------------------------------------------------------------------------
# Keyboard listener (pynput, runs in daemon thread)
# ---------------------------------------------------------------------------

# Map pynput key → (press_byte, release_byte)
WASD_MAP: dict[str, tuple[str, str]] = {
    "w": ("W", "w"),
    "s": ("S", "s"),
    "a": ("A", "a"),
    "d": ("D", "d"),
}

STEP_DELAY_MIN = 500
STEP_DELAY_MAX = 10000
STEP_DELAY_INC = 500


def _key_char(key) -> str | None:
    """Return the lowercase character for a key event, or None."""
    try:
        return key.char.lower() if key.char else None
    except AttributeError:
        return None


def on_press(key):
    # Emergency stop on Escape
    if key == keyboard.Key.esc:
        send("!")
        state.set_estop()
        return

    char = _key_char(key)
    if char is None:
        return

    # WASD movement
    if char in WASD_MAP:
        with state.lock:
            if char in state.active_keys:
                return  # suppress key-repeat
            state.active_keys.add(char)
        press_byte, _ = WASD_MAP[char]
        send(press_byte)
        return

    # Speed control (+/=  and  -/_)
    if char in ("+", "="):
        send("+")
        with state.lock:
            state.step_delay = max(STEP_DELAY_MIN,
                                   state.step_delay - STEP_DELAY_INC)
    elif char in ("-", "_"):
        send("-")
        with state.lock:
            state.step_delay = min(STEP_DELAY_MAX,
                                   state.step_delay + STEP_DELAY_INC)


def on_release(key):
    char = _key_char(key)
    if char and char in WASD_MAP:
        with state.lock:
            state.active_keys.discard(char)
        _, release_byte = WASD_MAP[char]
        send(release_byte)


listener = keyboard.Listener(on_press=on_press, on_release=on_release,
                             daemon=True)
listener.start()


# ---------------------------------------------------------------------------
# GUI (tkinter, main thread)
# ---------------------------------------------------------------------------

ARROW_MAP = {
    "w": "▲",
    "s": "▼",
    "a": "◄",
    "d": "►",
}

DIRECTION_LABEL = {
    "w": "Y+",
    "s": "Y-",
    "a": "X-",
    "d": "X+",
}


def build_gui():
    root = tk.Tk()
    root.title("Stage Controller")
    root.resizable(False, False)
    root.configure(bg="#1e1e1e")

    # --- Connection status ---
    if state.connected:
        conn_text = f"Connected: {state.port_name}"
        conn_color = "#4ec9b0"
    else:
        conn_text = "No Arduino detected"
        conn_color = "#f44747"

    lbl_conn = tk.Label(root, text=conn_text, fg=conn_color, bg="#1e1e1e",
                        font=("Consolas", 11))
    lbl_conn.pack(pady=(12, 4))

    # --- Direction arrows ---
    lbl_arrows = tk.Label(root, text="Idle", fg="#d4d4d4", bg="#1e1e1e",
                          font=("Consolas", 48), width=8)
    lbl_arrows.pack(pady=8)

    # --- Direction text ---
    lbl_dir = tk.Label(root, text="", fg="#9cdcfe", bg="#1e1e1e",
                       font=("Consolas", 14))
    lbl_dir.pack()

    # --- Speed ---
    lbl_speed = tk.Label(root, text=f"Speed: {state.step_delay} µs/step",
                         fg="#ce9178", bg="#1e1e1e", font=("Consolas", 14))
    lbl_speed.pack(pady=(8, 4))

    # --- Emergency Stop button ---
    def estop_clicked():
        send("!")
        state.set_estop()

    btn_estop = tk.Button(root, text="EMERGENCY STOP", bg="#cc0000",
                          fg="white", activebackground="#ff0000",
                          activeforeground="white",
                          font=("Consolas", 14, "bold"),
                          relief="raised", bd=3,
                          command=estop_clicked)
    btn_estop.pack(pady=(12, 4), ipadx=16, ipady=6)

    # --- Instructions ---
    instructions = (
        "WASD = move   +/- = speed   Esc = E-Stop"
    )
    lbl_help = tk.Label(root, text=instructions, fg="#6a9955", bg="#1e1e1e",
                        font=("Consolas", 10))
    lbl_help.pack(pady=(4, 12))

    # --- Periodic GUI update ---
    estop_clear_after = {"id": ""}  # mutable container for after-cancel

    def update_gui():
        # Check emergency-stop flash
        if state.consume_estop_flash():
            lbl_arrows.config(text="STOPPED", fg="#ff0000",
                              font=("Consolas", 36, "bold"))
            lbl_dir.config(text="")
            # Schedule clearing the flash after 1 second
            if estop_clear_after["id"]:
                root.after_cancel(estop_clear_after["id"])
            estop_clear_after["id"] = root.after(1000, clear_estop_flash)
        else:
            # Only update direction display if not in estop flash period
            with state.lock:
                keys = set(state.active_keys)
                delay = state.step_delay

            if keys:
                arrows = " ".join(ARROW_MAP[k] for k in ("w", "a", "s", "d")
                                  if k in keys)
                dirs = ", ".join(DIRECTION_LABEL[k]
                                 for k in ("w", "a", "s", "d") if k in keys)
                lbl_arrows.config(text=arrows, fg="#dcdcaa",
                                  font=("Consolas", 48))
                lbl_dir.config(text=dirs)
            else:
                lbl_arrows.config(text="Idle", fg="#6a6a6a",
                                  font=("Consolas", 48))
                lbl_dir.config(text="")

            lbl_speed.config(text=f"Speed: {delay} µs/step")

        root.after(50, update_gui)

    def clear_estop_flash():
        estop_clear_after["id"] = ""

    update_gui()

    # Centre on screen
    root.update_idletasks()
    w, h = root.winfo_width(), root.winfo_height()
    x = (root.winfo_screenwidth() - w) // 2
    y = (root.winfo_screenheight() - h) // 2
    root.geometry(f"+{x}+{y}")

    return root


def main():
    root = build_gui()
    try:
        root.mainloop()
    finally:
        # On exit: stop both axes and close serial
        send("!")
        if ser and ser.is_open:
            ser.close()
        listener.stop()


if __name__ == "__main__":
    main()
