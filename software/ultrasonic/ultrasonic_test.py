import os

os.system("sudo pigpiod")
from gpiozero import DistanceSensor
# from gpiozero.pins.pigpio import PiGPIOFactory

# my_factory = PiGPIOFactory()
sensor1 = DistanceSensor(echo=22, trigger=27, max_distance=3) # echo:15 trig:13
sensor2 = DistanceSensor(echo=23, trigger=24, max_distance=3) # echo:23 trig:24

try:
    while True:
        # obs_distance = sensor1.distance * 100
        # print(f"distance1 : {obs_distance}")
        obs_distance = sensor2.distance * 100
        print(f"distance2 : {obs_distance}")
finally:
    sensor1.close()
    sensor2.close()