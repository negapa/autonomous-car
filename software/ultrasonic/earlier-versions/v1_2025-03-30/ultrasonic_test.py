import os

os.system("sudo pigpiod")
from gpiozero import DistanceSensor
from gpiozero.pins.pigpio import PiGPIOFactory

my_factory = PiGPIOFactory()
sensor = DistanceSensor(echo=22, trigger=27, max_distance=3, pin_factory=my_factory) # echo:15 trig:13

try:
    while True:
        obs_distance = sensor.distance * 100
        print(f"distance {obs_distance}")
finally:
    sensor.close()