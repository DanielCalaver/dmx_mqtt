# MQTT + ENTTEC DMX USB PRO Bridge — Complete Setup & Reference

**Date:** May 21, 2026  
**Workspace:** `E:\workspace\mqtt`

---

## Overview

This project creates bridges (Python and C#) that:
- Read DMX data from an **ENTTEC DMX USB PRO** device via USB serial
- Parse the ENTTEC packet protocol (`0x7E...0xE7`)
- Publish DMX channels to an MQTT broker
- Enable remote DMX control and monitoring over MQTT

**Two implementations provided:**
- `dmx_mqtt_bridge.py` — Python (lightweight, no SDK needed)
- `Program.cs` + `EnttecDmxMqttBridge.csproj` — C# (compiled, native Windows service ready)

---

## Why Python Does NOT Need the ENTTEC SDK

### The ENTTEC Device Protocol

The ENTTEC DMX USB PRO is fundamentally a **serial/USB device** that:
- Exposes itself as a COM port in Windows Device Manager
- Communicates via a simple, **documented packet protocol**
- Uses standard 57600 8N2 serial settings
- Frames packets with: `0x7E [label] [length] [data] 0xE7`

### Why the SDK is Optional

The official ENTTEC SDK is merely a **wrapper** that:
- Handles the same packet framing
- Provides helper functions for common tasks
- Compiles to `.dll` or library form

Since the protocol is public and simple, Python can:
- Use the generic `pyserial` library to open the COM port
- Implement the packet framing in plain Python (lightweight, no external C library needed)
- Parse DMX data without SDK functions

**Comparison:**
| Approach | Pros | Cons |
|----------|------|------|
| **Python (no SDK)** | Lightweight, portable, no native library | Must implement packet logic manually |
| **C# (no SDK)** | Same — uses `System.IO.Ports` | Must implement packet logic manually |
| **Official SDK (any language)** | Pre-built packet handling | Requires SDK download, compiled binary, potential licensing |

---

## Installation & Setup

### Prerequisites

#### Windows Driver (Required)

1. **Download & install ENTTEC driver:**
   - Extract: `C:\Users\Dani\Downloads\CDM v2.12.36.4 WHQL Certified.zip`
   - Extract to: `C:\Temp\CDM` (or anywhere temporary)
   - Open Device Manager
   - Plug in ENTTEC device
   - Right-click unknown device → **Update driver** → **Browse my computer**
   - Point to extracted folder → Install

2. **Verify:**
   - Device Manager → Ports (COM & LPT) → should show `USB Serial Port (COMx)`
   - Note the COM port number (example: `COM4`)

#### MQTT Broker (Required)

Install **Mosquitto** or use Docker:

**Option A: Mosquitto (Windows)**
```powershell
# Via Chocolatey
choco install mosquitto

# Or download from https://mosquitto.org/download/
```

Verify it's running (auto-starts as Windows service):
```powershell
Get-Service mosquitto
```

**Option B: Docker**
```powershell
docker run -it -p 1883:1883 eclipse-mosquitto:latest
```

---

### Python Setup

#### Environment

Create and activate a virtual environment:
```powershell
cd e:\workspace\mqtt
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

#### Dependencies

Install required packages:
```powershell
python -m pip install paho-mqtt pyserial
```

**Important:** We use `paho-mqtt` 2.x (latest) with compatibility fixes in the code.

#### Files

- `dmx_mqtt_bridge.py` — Main bridge
- `test_mqtt_subscriber.py` — Test subscriber to verify messages
- `serial_monitor.py` — Diagnostic tool to check raw serial data

---

### C# Setup

#### Environment

Requires: .NET SDK 10.0+ (you have 10.0.203)

#### Dependencies

Restore NuGet packages:
```powershell
cd e:\workspace\mqtt
dotnet restore --source https://api.nuget.org/v3/index.json
```

Uses: `MQTTnet` 4.0.1+ for MQTT communication

#### Files

- `Program.cs` — Main bridge (top-level statements)
- `EnttecDmxMqttBridge.csproj` — Project file with dependencies

---

## Running the Bridges

### Python Bridge

**Basic usage:**
```powershell
cd e:\workspace\mqtt
.\.venv\Scripts\Activate.ps1
python .\dmx_mqtt_bridge.py --port COM4
```

**Full options:**
```powershell
python .\dmx_mqtt_bridge.py \
  --port COM4 \
  --mqtt-broker localhost \
  --mqtt-port 1883 \
  --topic-root dmx \
  --universe 1 \
  --request-input
```

**Parameters:**
- `--port` — Serial port (required; e.g., `COM4`, `COM3`)
- `--mqtt-broker` — Broker address (default: `localhost`)
- `--mqtt-port` — Broker port (default: `1883`)
- `--topic-root` — MQTT topic prefix (default: `dmx`)
- `--universe` — DMX universe number (default: `1`)
- `--request-input` — Send device initialization packet (try if no data)

### C# Bridge

**Build:**
```powershell
cd e:\workspace\mqtt
dotnet build --source https://api.nuget.org/v3/index.json
```

**Run:**
```powershell
dotnet run -- COM4 localhost 1883 dmx 1
```

**Format:** `dotnet run -- [port] [broker] [port] [topic] [universe]`

---

## Testing & Verification

### Method 1: Python MQTT Subscriber

Lightweight test script that subscribes to all DMX topics:

```powershell
cd e:\workspace\mqtt
python .\test_mqtt_subscriber.py
```

**Expected output (when DMX is flowing):**
```
Connected with code 0
Topic: dmx/1 | Channels: 512 | Data: {"timestamp": 1716290005324, "channels": [0, 128, 255...
Topic: dmx/1/1 | Value: 0
Topic: dmx/1/2 | Value: 128
Topic: dmx/1/3 | Value: 255
```

### Method 2: Mosquitto CLI

If you have mosquitto CLI tools in PATH:
```powershell
mosquitto_sub -h localhost -t "dmx/#" -v
```

If NOT in PATH, use full path:
```powershell
& "C:\Program Files\mosquitto\mosquitto_sub.exe" -h localhost -t "dmx/#" -v
```

### Method 3: MQTT Explorer (GUI)

Download: https://github.com/thomasnordquist/MQTT-Explorer/releases

- Extract and run
- Connect to `localhost:1883`
- Browse topic tree under `dmx/`
- Watch channels update in real-time

---

## Troubleshooting

### Issue: No DMX Messages Received

**Diagnostic: Check if device is sending serial data**

```powershell
python .\serial_monitor.py COM4
```

Watch for 10 seconds:
- **Hex bytes like `7E 05 ...`** → Device is sending (bridge parsing may be wrong)
- **Just dots `.`** → Device is NOT sending data

**Solutions:**

1. **Device not streaming DMX:**
   - Is a DMX lighting fixture/controller connected to the ENTTEC's **DMX IN** port?
   - The device only *relays* incoming DMX; it doesn't generate it.
   - Without a DMX source, there's nothing to bridge.

2. **Try initialization packet:**
   ```powershell
   python .\dmx_mqtt_bridge.py --port COM4 --request-input
   ```

3. **Check device configuration:**
   - Consult ENTTEC manual for your model
   - Some devices have physical switches or software settings to enable output mode
   - Try official ENTTEC software to verify device works

4. **Verify driver installation:**
   - Device Manager should show `USB Serial Port (COMx)` under **Ports (COM & LPT)**
   - If still shows "Unknown Device," driver needs reinstall

### Issue: `ModuleNotFoundError: No module named 'paho'`

**Solution:** Install into active virtualenv:
```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install paho-mqtt pyserial
```

### Issue: `ConnectionRefusedError` on MQTT broker

**Solution:** Start the broker:
```powershell
# If Mosquitto is installed
Get-Service mosquitto | Start-Service

# Or via Docker
docker run -it -p 1883:1883 eclipse-mosquitto:latest
```

### Issue: `DeprecationWarning: Callback API version 1 is deprecated`

This is a paho-mqtt 2.x compatibility notice. The code works fine; the warning is informational. To silence, update to paho-mqtt 3.x callback API (optional upgrade).

### Issue: `AttributeError: module 'serial' has no attribute 'Serial'`

**Solution:** Ensure `pyserial` is installed (not a conflicting `serial` module):
```powershell
python -m pip uninstall serial -y
python -m pip install pyserial==3.5
```

---

## MQTT Topic Structure

### Full Frame Topic

**Topic:** `dmx/[universe]`

**Payload (JSON):**
```json
{
  "timestamp": 1716290005324,
  "channels": [0, 128, 255, 64, ...]
}
```

### Per-Channel Topics

**Topics:** `dmx/[universe]/[1-512]`

**Payload:** Integer string (e.g., `"128"`)

**Example:**
- `dmx/1/1` → `"0"`
- `dmx/1/2` → `"128"`
- `dmx/1/3` → `"255"`

---

## ENTTEC Packet Protocol Reference

### Frame Structure

```
[Start]  [Label] [Length Lo] [Length Hi] [Payload...] [End]
  0x7E      byte    byte        byte      variable    0xE7
```

### Labels

- `0x05` — DMX input (device → PC)
- `0x06` — DMX output (PC → device)

### DMX Payload

```
[Start Code] [Channel 1] [Channel 2] ... [Channel 512]
   byte         byte        byte           byte
   (usually 0)    0-255       0-255         0-255
```

**Example packet (simplified):**
```
7E 05 01 02 00 FF AA 7F E7
│  │  │  │  │  │  │  │  │
Start Label───┘  Length (513 bytes)  Payload  End
                 (01 02 = 0x0201 = 513 little-endian)
```

---

## Files Created

| File | Purpose |
|------|---------|
| `dmx_mqtt_bridge.py` | Python MQTT bridge (main) |
| `test_mqtt_subscriber.py` | Python MQTT test subscriber |
| `serial_monitor.py` | Serial port diagnostic tool |
| `Program.cs` | C# bridge source |
| `EnttecDmxMqttBridge.csproj` | C# project file |
| `README.md` | Initial project README |
| `README_CSharp.md` | C# setup guide |
| `.venv/` | Python virtual environment |

---

## Next Steps

1. **Verify DMX source:** Ensure a lighting fixture or DMX controller is connected to the ENTTEC device.
2. **Run diagnostic:** Use `serial_monitor.py` to confirm data flow.
3. **Deploy bridge:** Choose Python or C# based on your environment.
4. **Subscribe to MQTT:** Test with subscriber script or MQTT Explorer.
5. **Integrate downstream:** Connect your lighting/control software to the MQTT broker.

---

## Key Takeaways

✅ **No SDK needed for Python** — serial protocol is simple enough to implement with `pyserial` + 100 lines of code.

✅ **Both Python and C# use the same protocol** — no official SDK required, just serial I/O + packet framing.

✅ **Driver is essential** — ENTTEC device must appear as a Windows COM port; install the CDM driver first.

✅ **MQTT broker required** — Mosquitto or Docker provides the message queue.

✅ **Testing is critical** — Use diagnostic tools to verify each layer (driver → serial → parsing → MQTT).

---

**Questions?** Run `serial_monitor.py` and share the output if anything seems stuck.
