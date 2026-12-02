#!/usr/bin/env python3
"""Thermostat for the power board's cooling fan (runs on the Jetson, talks to the board over USB-C).

Board side (already on the PCB, no firmware):
  MCP2221A USB-to-I2C bridge  ->  I2C bus
  INA238 x6 at 0x40..0x45     ->  DIETEMP register 0x06, 125 m°C per LSB in bits 15:4
                                  (0x40 input, 0x41 Jetson-1, 0x42 Jetson-2, 0x43 12 V display, 0x44 12 V sensor, 0x45 5 V)
  TCA9535 0x20, port 1 bit 2  ->  SW_FANS (eFuse enable of J1711 "FANS 12V"; pulled up = ON by default)
  TCA9535 0x22, port 1 bit 2  ->  FLT_FANS (eFuse fault, active low)

Install:  pip install EasyMCP2221
Run:      python3 fan_control.py            (Ctrl-C to stop; leaves the fan ON when it exits)
"""
import time, sys
import EasyMCP2221

INA = {0x40: "input", 0x41: "jetson1", 0x42: "jetson2", 0x43: "12v_disp", 0x44: "12v_sens", 0x45: "5v"}
EXP_SW, EXP_FLT = 0x20, 0x22
FAN_BIT = 2                       # port 1, bit 2 (P12) on both expanders
ON_AT, OFF_AT = 45.0, 38.0        # °C, die temperature of the hottest INA238 (hysteresis 7 °C)
ALARM_AT = 85.0                   # °C, warn loudly

mcp = EasyMCP2221.Device()

def rd(addr, reg, n):
    mcp.I2C_write(addr, [reg], kind="nonstop")
    return mcp.I2C_read(addr, n, kind="restart")

def wr(addr, reg, val):
    mcp.I2C_write(addr, [reg, val & 0xFF])

def die_temp(addr):
    raw = int.from_bytes(rd(addr, 0x06, 2), "big", signed=True)
    return (raw >> 4) * 0.125

def fan(on):
    """ON = release the pin (input, pulled up by the board); OFF = drive it low."""
    cfg = rd(EXP_SW, 0x07, 1)[0]          # configuration port 1 (1 = input)
    out = rd(EXP_SW, 0x03, 1)[0]          # output port 1
    if on:
        wr(EXP_SW, 0x07, cfg | (1 << FAN_BIT))
    else:
        wr(EXP_SW, 0x03, out & ~(1 << FAN_BIT))
        wr(EXP_SW, 0x07, cfg & ~(1 << FAN_BIT))

def fan_fault():
    return not (rd(EXP_FLT, 0x01, 1)[0] >> FAN_BIT) & 1   # input port 1, active low

state = True
fan(True)
try:
    while True:
        temps = {}
        for a, n in INA.items():
            try:
                temps[n] = die_temp(a)
            except Exception:
                temps[n] = None
        valid = [t for t in temps.values() if t is not None]
        hottest = max(valid) if valid else None
        if hottest is None or len(valid) < len(INA):
            want = True                                   # fail safe: any sensor missing -> fan on
        elif state:
            want = hottest > OFF_AT
        else:
            want = hottest >= ON_AT
        if want != state:
            fan(want); state = want
        msg = " ".join("%s=%s" % (n, "--" if t is None else "%.1f" % t) for n, t in temps.items())
        print("%s  fan=%s%s" % (msg, "ON" if state else "off", "  FAN FAULT" if fan_fault() else ""), flush=True)
        if hottest is not None and hottest >= ALARM_AT:
            print("WARNING: board above %.0f °C - reduce load or check the fan" % ALARM_AT, file=sys.stderr, flush=True)
        time.sleep(2.0)
except KeyboardInterrupt:
    fan(True)
