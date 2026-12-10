# Autonomous car

The electronics and vision code I made for my my university team's self driving car (Iran Open RoboCup, TechOlympics, Fira Autonomous Vehicle league). The car is small and drives on a Raspberry Pi using classical computer vision with OpenCV, with no machine
learning. This repo only has my own parts of it: the control board, the ultrasonic distance sensing, and the traffic-sign
detection. The rest of the car's software is not included.

![The assembled control board](hardware/images/assembled_board.png)

## What is in here

| Folder | What it is |
|---|---|
| [`hardware/`](hardware) | The control board I designed in Altium Designer and soldered myself: power supply, motor driver and sensor connections on one PCB. Schematic, layout, parts list, photo. |
| [`software/ultrasonic/`](software/ultrasonic) | Python for reading the SRF05 distance sensors on the board's headers, with the earlier approaches kept next to the final one. |
| [`software/sign-detection/`](software/sign-detection) | OpenCV code that finds traffic signs in a camera frame and returns the closest one with its distance. Three versions, from 10 to 13 April 2025. |

## How the pieces fit together
The board sits between the battery, the Raspberry Pi, the motors, the steering servo and the sensors. The ultrasonic
sensors plug into its headers, and the echo lines are brought down to the Pi's 3.3 V level on the board, so the Python in
`software/ultrasonic/` can read them from the Pi's GPIO pins. The sign detector is separate: it works on frames from the
camera and says which sign is closest and how far away it is.

## Layout
```
hardware/                 the control board
  README.md               how the board works
  control_board.PcbDoc    Altium layout
  schematic_PCB6.pdf      schematic
  parts.csv                 parts list
  images/                 photo, layout render, block diagram
software/
  ultrasonic/             final test script, hand-written drivers, earlier versions
  sign-detection/         final sign.py, reference images, earlier versions
```

## Notes
- The code is meant for the car: it expects a Raspberry Pi with the board and a camera. The sign detector also runs on a
  PC with a webcam (see its README).
- Each software folder has its latest version at the top and the earlier versions in `earlier-versions/`, named with the
  date of the original file. They were added to git later, so the commit dates are not the dates the code was written.
