"""Optional project UART application for MechDog's vendor MicroPython runtime.

CMD|7|$ returns X/Y tilt and relative Z heading in degrees. Leave the dog
stationary at boot for gyro bias sampling; positive yaw must be verified
by turning the chassis left by hand. This file is installed on the ESP32
separately from the Jetson packages.
"""
import struct
import time

import Hiwonder
import Hiwonder_IIC
from HW_MechDog import MechDog


YAW_SIGN = 1
LEASE_MS = 350
# The Jetson bridge uses only forward gaits supported by this firmware.
GAITS = {0: (0, 0), 1: (50, -30), 2: (50, -15), 3: (80, 0), 4: (50, 15), 5: (50, 30)}


def gyro_z_reader(bus):
    # The vendor IMU driver has already initialized the sensor and its range.
    devices = bus.scan()
    for addr in (0x6A, 0x6B):
        if addr in devices and bus.readfrom_mem(addr, 0x00, 1)[0] == 0x05:
            fs = (bus.readfrom_mem(addr, 0x04, 1)[0] >> 4) & 7
            sensitivity = 2048 >> fs  # QMI8658, LSB per degree/second
            return lambda: struct.unpack('<h', bus.readfrom_mem(addr, 0x3F, 2))[0] / sensitivity
    for addr in (0x68, 0x69):
        if addr in devices and (bus.readfrom_mem(addr, 0x75, 1)[0] & 0x7E) == 0x68:
            fs = (bus.readfrom_mem(addr, 0x1B, 1)[0] >> 3) & 3
            sensitivity = (131.0, 65.5, 32.8, 16.4)[fs]
            return lambda: struct.unpack('>h', bus.readfrom_mem(addr, 0x47, 2))[0] / sensitivity
    raise OSError('No supported MechDog gyro on I2C bus')


def run():
    dog = MechDog()
    dog.move(0, 0)
    uart = Hiwonder.UART(9600)
    bus = Hiwonder_IIC.IIC(1)
    imu = Hiwonder_IIC.MPU(bus)
    sonar = Hiwonder_IIC.I2CSonar(bus)
    gyro_z = gyro_z_reader(bus)

    bias = 0.
    for _ in range(100):
        bias += gyro_z()
        time.sleep_ms(20)
    bias /= 100
    yaw = 0.
    mode = 0
    previous = last_motion = time.ticks_ms()
    try:
        while True:
            now = time.ticks_ms()
            yaw += YAW_SIGN * (gyro_z() - bias) * time.ticks_diff(now, previous) / 1000
            previous = now
            if mode and time.ticks_diff(now, last_motion) >= LEASE_MS:
                mode = 0
                dog.move(0, 0)
            if uart.contains_data("CMD"):
                packet = uart.read_uart_cmd()
                if packet:
                    args = uart.parse_uart_cmd(packet)
                    code = int(args[0])
                    if code == 3:
                        requested = int(args[1])
                        mode = requested if requested in GAITS else 0
                        last_motion = now
                        if not mode:
                            dog.move(0, 0)
                    elif code == 4 and int(args[1]) == 1:
                        uart.send_data("CMD|4|{}|$".format(round(sonar.getDistance()*10)))
                    elif code in (5, 7):
                        x, y = imu.read_angle()[:2]
                        if code == 5:
                            uart.send_data("CMD|5|{}|{}|$".format(x, y))
                        else:
                            uart.send_data("CMD|7|{}|{}|{:.3f}|$".format(x, y, yaw))
                    elif code == 6:
                        uart.send_data("CMD|6|{}|$".format(Hiwonder.Battery_power()))
            if mode:
                dog.move(*GAITS[mode])
            time.sleep_ms(10)
    finally:
        dog.move(0, 0)


Hiwonder.startMain(run)
