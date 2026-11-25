# Ultrasonic distance sensing

Reads SRF05 ultrasonic distance sensors through the control board and prints the distance in centimetres. The sensors plug
into the board's headers, and the board brings the echo signal down to the Pi's 3.3 V level
(see [how the board does it](../../hardware/README.md#ultrasonic-sensors)). The board has three sensor headers; the code
here reads two of them.

## Final version: `ultrasonic_test.py`
Uses gpiozero's `DistanceSensor` for two sensors, with BCM pin numbers:

| Sensor | Echo | Trigger |
|---|---|---|
| First | 22 | 27 |
| Second | 23 | 24 |

Both have `max_distance=3` (metres) and the default pin driver. The loop prints the second sensor's distance; the print
lines for the first one are commented out. The script starts the pigpio daemon with `sudo pigpiod`, although its pigpio pin
factory lines are commented out in this version.

## Hand-written drivers: `hand_written_drivers.py`
Two classes copied unchanged from the car's I/O file (dated 3 Apr 2025):
- **`Ultrasonic_old`** is edge-triggered. A callback records the time of the echo pin's rising and falling edge, and the
  distance is `elapsed time × 34300 / 2` cm.
- **`Ultrasonic`** polls. It sends a 10 µs trigger pulse, waits for the echo pin to go high and then low, and computes
  `pulse duration × 17150` (half the speed of sound in cm/s). Results outside 2 to 400 cm are returned as `-1`.

Both use the usual way of timing an ultrasonic echo. For pin numbers, the file's header selects BOARD numbering, which
`Ultrasonic` uses. Physical pins 13 and 15 are the same pins as BCM 27 and 22 in the test scripts, which matches the
`echo:15 trig:13` comments in them. `Ultrasonic_old` switches to BCM numbering in its constructor.

In the car's robot code these classes are only referenced in commented-out lines. The car read its sensors with gpiozero's
`DistanceSensor` instead.

## Versions
Each earlier script is a snapshot in `earlier-versions/`, named with the date of the original file.

| Version | Date | What it does |
|---|---|---|
| `v1_2025-03-30` | 30 Mar 2025 | One sensor (echo 22, trigger 27) through gpiozero with the pigpio pin driver |
| `v2_2025-04-08` | 8 Apr 2025 | The same sensor with gpiozero's default pin driver (the pigpio lines are commented out) |
| `ultrasonic_test.py` (final) | 10 Apr 2025 | Two sensors, default pin driver |

## Running it
On a Raspberry Pi with the sensors connected:
```
python ultrasonic_test.py
```
It needs `gpiozero` and, for the `sudo pigpiod` line, the pigpio package. Press Ctrl+C to stop; the sensors are closed
afterwards.
