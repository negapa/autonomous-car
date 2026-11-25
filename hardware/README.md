# Control board for an autonomous car

A power and motor-control board I designed for my university team's self-driving car (Iran Open RoboCup, self-driving car
league). Before it, the car was a pile of loose modules and jumper wires. This board puts the power supply, the motor
driver and the sensor connections on one PCB between the battery and a Raspberry Pi.

I drew the schematic, read the datasheets to work out how each part should be connected, designed the board in Altium
Designer, drew some of the footprints myself to match parts that are sold in my country, had the board manufactured, and
soldered it. It is single-sided, with a few jumper wires where a second layer would have been needed.

![The assembled board](images/assembled_board.png)

## What the board does

![Block diagram](images/block_diagram.svg)

| Block | Parts | Job |
|---|---|---|
| Battery input | BAT1, charge jack J1, F1, S2 | Takes in the battery, fuses it, and switches the whole board |
| Battery check | S1, Multimeter1 | Pressing S1 puts the battery voltage on a header for a multimeter |
| 5 V rail | LM1 (LM2576), F2, LED D16 | Powers the Pi, the motor driver's logic and the sensors |
| Servo rail | LM2 (LM2576), R6, F3, LED D15 | A second supply for the servo that I can tune with a trimmer |
| Motor driver | U1 (L298N), D1 to D8, C1 | Drives the two rear DC motors from the Pi's signals |
| Ultrasonic interface | UltraS1 to UltraS3, R1 to R4, R7, R8 | Brings the sensors' 5 V echo down to the Pi's level |
| Servo signal | Pser1, PSerO1, R5 | Passes the PWM signal to the servo through a pull-down |

## How it works

### Power
The battery is a 3-cell Li-Po (about 9 to 12.6 V). It goes through a fuse (F1) and a toggle switch (S2) onto one switched
rail, called `Vin2` in the schematic. Three things are connected to it: the motor driver and two LM2576 step-down
regulators.

The two regulators are built the same way: an LM2576, a 100 µH inductor, a Schottky diode, and a 2200 µF capacitor at the
input and at the output. The first makes the 5 V rail. The second feeds the steering servo, and its output can be changed
with the trimmer R6, so the voltage can be matched to the servo. That net is named `V5.9` in the schematic. Each output
has its own fuse and its own LED, and a third LED (D17) shows that the battery rail is on.

### Motor driver
The L298N has two H-bridges, one for each rear motor. Its inputs and enable pins come from the Pi through two 3-pin headers
(P1 and P3), and the motors connect to P2 and P4. Every output has a 1N4007 diode to the supply and another to ground, to
absorb the voltage spike a motor makes when it is switched off. The current-sense pins are tied to ground, so the board
does not measure motor current.

### Ultrasonic sensors
There are three headers for SRF05 sensors (GND, echo, trigger, 5 V). The sensor's echo signal is 5 V, but the Pi's GPIO
pins work at 3.3 V, so each echo line goes through a 330 Ω and a 470 Ω resistor to ground and the Pi reads the middle point:
5 V × 470 / (330 + 470) ≈ 2.9 V. The trigger goes straight from the Pi to the sensor.

### Servo signal and pull-down
The PWM signal from the Pi reaches the servo header through R5, a 4.7 kΩ pull-down to ground. It is there to stop jitter
and unintended control signals on the servo when the Pi pin is not driving the line.

### Layout and build
All 60 components are on the top side and the copper is on the bottom. Where one track would have had to cross another, I
used a jumper wire instead (there are five). I drew custom footprints for some parts so that they match what I could buy
locally. The photo above shows the board as it was built from this design.

![Layout render](images/layout_render.jpg)

## Files

| File | What it is |
|---|---|
| `control_board.PcbDoc` | Altium Designer PCB layout (the source file) |
| `schematic_PCB6.pdf` | Schematic, plus two views of the layout |
| `BOM.csv` | Parts list taken from the schematic |
| `images/` | Photo of the assembled board, layout render, block diagram |

## Notes
- This is the sixth version of the design (the schematic PDF is named PCB6). I drew several boards before it and I no longer
  have those files, so only this one is in the repo. The ultrasonic and sign-detection code that goes with this board is in
  [`../software`](../software).
- I did not record which LM2576 variant I soldered. The schematic uses the `LM2576S-5.0` symbol. The fuse ratings and the
  Schottky diode part are not recorded either, which is why they are marked "not stated" in the BOM.
- Altium stores file paths and library details inside its files. I overwrote some of that text (my folder paths and the
  contact details of a component-library author) in the PcbDoc and the PDF. The design itself is unchanged.
