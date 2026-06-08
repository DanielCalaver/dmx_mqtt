import serial
import sys

port = sys.argv[1] if len(sys.argv) > 1 else "COM4"
baudrate = 57600

try:
    ser = serial.Serial(port=port, baudrate=baudrate, bytesize=serial.EIGHTBITS,
                        parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_TWO,
                        timeout=0.5)
    print(f"Opened {port} at {baudrate} bps")
    print("Listening for data (Ctrl+C to stop)...\n")
    
    byte_count = 0
    while True:
        data = ser.read(1024)
        if data:
            byte_count += len(data)
            print(f"Received {len(data)} bytes (total: {byte_count})")
            print(f"  Hex: {data.hex()}")
            print(f"  ASCII: {repr(data)}")
            print()
        else:
            print(".", end="", flush=True)
except Exception as e:
    print(f"Error: {e}")
finally:
    if ser.is_open:
        ser.close()
