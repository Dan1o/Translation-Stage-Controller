# Translation Stage Controller

A Python-based controller for a 2-axis linear actuator stage driven by an Arduino. The stage provides X-Y plane movement using two linked linear actuators (bottom actuator = Y axis, top actuator = X axis).

## Hardware Setup

| Component | Pins |
|-----------|------|
| Bottom actuator — Y axis (direction) | D2 |
| Bottom actuator — Y axis (step) | D3 |
| Top actuator — X axis (direction) | D5 |
| Top actuator — X axis (step) | D6 |

The two actuators are driven by stepper motor drivers compatible with STEP/DIR signalling (e.g. DRV8825, A4988). The default microstepping resolution assumes **6400 steps/revolution**.

## Project Structure

```
Translation-Stage-Controller/
├── arduino_controller/
│   └── arduino_controller.ino   # Arduino sketch (serial command state machine)
└── stage_controller.py          # Python host program (GUI + keyboard + serial)
```

## Getting Started

### 1. Upload the Arduino sketch

Open `arduino_controller/arduino_controller.ino` in the Arduino IDE, select your board and COM port, and upload.

### 2. Install Python dependencies

```bash
pip install pyserial pynput
```

> `tkinter` is included with Python on all platforms.

### 3. Run the Python controller

```bash
python stage_controller.py
```

The script auto-detects the Arduino COM port (searches for Arduino / CH340 / CP210x identifiers). The GUI window will open automatically.

## Controls

| Key | Action |
|-----|--------|
| `W` | Move Y+ (hold to move, release to stop) |
| `S` | Move Y- (hold to move, release to stop) |
| `A` | Move X- (hold to move, release to stop) |
| `D` | Move X+ (hold to move, release to stop) |
| `+` / `=` | Increase speed (decrease step delay) |
| `-` | Decrease speed (increase step delay) |
| `Esc` | **Emergency stop** — halts both axes immediately |

Diagonal movement is supported: hold two direction keys simultaneously (e.g. `W` + `D`) to move along both axes at once.

## GUI

The popup window displays:

- **Direction arrows** — Unicode arrows (▲▼◄►) showing active movement direction(s)
- **Speed** — current step delay in µs/step (default: 3000 µs, range: 500–10000 µs)
- **Connection status** — detected COM port name
- **EMERGENCY STOP button** — red button equivalent to pressing `Esc`

## Serial Protocol

The Python script sends single ASCII bytes to the Arduino at **9600 baud**:

| Byte | Action |
|------|--------|
| `W` | Start Y+ |
| `S` | Start Y- |
| `w` / `s` | Stop Y axis |
| `D` | Start X+ |
| `A` | Start X- |
| `d` / `a` | Stop X axis |
| `+` | Speed up (−500 µs step delay) |
| `-` | Speed down (+500 µs step delay) |
| `!` | Emergency stop — halt both axes |

## Speed Range

| Setting | Step delay |
|---------|-----------|
| Fastest | 500 µs/step |
| Default | 3000 µs/step |
| Slowest | 10000 µs/step |

Each `+` or `-` keypress adjusts the delay by 500 µs.

## Requirements

- Python 3.10+
- `pyserial`
- `pynput`
- Arduino (Uno, Mega, Nano, or compatible)
- Two stepper motor drivers (STEP/DIR interface)
