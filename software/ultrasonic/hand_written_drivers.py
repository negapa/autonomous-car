# The two hand-written sensor classes, taken unchanged from io_interface.py (file dated 3 Apr 2025).
import RPi.GPIO as GPIO
import time

GPIO.setmode(GPIO.BOARD)

class Ultrasonic_old:
    def __init__(self, trig_pin, echo_pin):
        self.trig_pin = trig_pin
        self.echo_pin = echo_pin
        self.__start_time = 0
        self.__end_time = 0
        self.distance = 0
        
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(self.trig_pin, GPIO.OUT)
        GPIO.setup(self.echo_pin, GPIO.IN)

        GPIO.add_event_detect(self.echo_pin, GPIO.BOTH, callback=self.__echo_callback)

    def send_trigger_pulse(self):
        GPIO.output(self.trig_pin, True)
        time.sleep(0.00001)
        GPIO.output(self.trig_pin, False)

    def __echo_callback(self, channel):
        if GPIO.input(self.echo_pin):
            self.__start_time = time.time()
        else:
            self.__end_time = time.time()
            self.__calculate_distance()

    def __calculate_distance(self):
        time_elapsed = self.__end_time - self.__start_time
        self.distance = (time_elapsed * 34300) / 2
        print(f"Distance: {self.distance:.2f} cm")

class Ultrasonic:
    def __init__(self, trig, echo):
        self.TRIG = trig
        self.ECHO = echo
        GPIO.setup(trig, GPIO.OUT)
        GPIO.setup(echo,GPIO.IN)
        GPIO.output(trig, False)
        self.result = -1

    def get_distanse(self):
        GPIO.output(self.TRIG, True)
        time.sleep(0.00001)
        GPIO.output(self.TRIG, False)

        while GPIO.input(self.ECHO)==0:
            pulse_start = time.time()

        while GPIO.input(self.ECHO)==1:
            pulse_end=time.time()

        pulse_duration=pulse_end-pulse_start
        distance = pulse_duration*17150
        distance = distance - 0.5
        if distance > 2 and distance < 400:
            self.result = distance
        else:
            self.result = -1

        GPIO.output(self.TRIG, False)
        return self.result
