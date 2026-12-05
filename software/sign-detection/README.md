# Traffic-sign detection

Finds traffic signs in a camera frame using OpenCV only (no machine learning) and returns the closest sign and how far away
it is. In the car's code, the robot's main loop imports this class and asks it about each camera frame.

## Signs it recognises

| Sign | How it is recognised |
|---|---|
| Stop | An octagon: 8 corners, with an area-to-perimeter ratio in a set range |
| Do Not Enter | A round shape with more red pixels than blue |
| Left, right, straight | A round blue shape; the direction comes from where the white arrow sits |
| Dead End | A square shape, compared with a reference image |

## How the latest version works (`sign.py`)
1. **Find edges.** The frame is turned into a blue mask (HSV) and into grayscale, and `auto_canny` runs on both. It picks the
   Canny thresholds from the image's median brightness, so there are no fixed numbers to tune.
2. **Blue pass (arrow signs).** Round contours in the blue mask are warped to a fixed size, and the white pixels are summed
   in thirds and quadrants. Where the most white sits decides left, right or straight.
3. **Grayscale pass (everything else).** Each contour gets a shape test (corner count from `approxPolyDP`, circularity
   `4πA/P²`, aspect ratio). A circle with no blue sign found becomes Do Not Enter if red wins. An octagon is Stop. A square
   is warped flat, thresholded halfway between its darkest and brightest pixel, and XOR-ed with the dead-end reference. If
   fewer than 19000 pixels differ, it is Dead End.
4. **Distance.** `distance = sign width × focal length / width in pixels`, using a sign width of 8 cm and a focal length of
   780 px. The helper `get_focal_length` prints the focal length from a sign held at a known distance.
5. **Result.** The sign with the smallest distance is returned as `(name, distance)`, or `None` if nothing is found. The
   names are `Stop`, `dont`, `left`, `right`, `straight` and `Dead End`.

## Versions
The code changed over four days. Each earlier version is a snapshot in `earlier-versions/`, named with the date of the
original file.

| Version | Date | What changed |
|---|---|---|
| `v1_2025-04-10` | 10 Apr 2025 | First version: one grayscale-edge pass with shape tests, a colour check and template comparison. Focal length 260 px. |
| `v2_2025-04-11` | 11 Apr 2025 | Focal length re-measured (360 px). Round signs are cleaned up with CLAHE contrast enhancement. Arrow direction comes from the left and right halves of the sign. Added a Raspberry Pi camera path and `main.py`. |
| `sign.py` (latest) | 13 Apr 2025 | Added the blue-mask pass. The round sign is warped with a perspective transform instead of a CLAHE crop. Arrow direction now uses thirds and quadrants. A separate red-circle test for Do Not Enter. Blue lower value bound 60 to 40. Focal length re-measured (780 px). The forward reference image was replaced; the old one is kept as `old_forward.png`. |

## Running it
```
cd software/sign-detection
python sign.py
```
It needs `opencv-python` and `numpy` (`pip install -r requirements.txt`). It opens camera index 1, shows debug windows (`DEVMODE = True`), and stops on Esc.
The reference images are read from `reference_signs/` relative to the folder you run it from.

The earlier versions are snapshots and are not set up to run on their own. `v1` also reads `reference_signs/`; `v2` reads
its images from the same folder as the script, and its forward arrow is `old_forward.png` under the name `new_forward.png`.

## Tuning
The colour ranges (red and blue in HSV), the minimum area, and the two XOR thresholds are set in `Merge.__init__`. They were
tuned for one camera and one lighting setup, so a different camera needs the focal length and the blue range measured again.
