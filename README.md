# Classroom Sunshade Lab

Classroom Sunshade Lab is a Python and Tkinter simulator for two secondary
STEM lessons. Students investigate how the angle of incoming light changes
the shadow on a classroom window. They measure a paper model, write a
geometric calculation in Python, and compare board lengths to make an
engineering recommendation.

The simulation uses a 120 cm window and two classroom scenarios: 60° for
summer and 30° for winter. The design must shade at least 50% of the window
in summer and leave at least 75% of its height in direct light in winter.

## Download and start

1. On GitHub, select **Code → Download ZIP** and extract the archive.
2. Install Python 3.8 or later with Tkinter if needed. No third-party Python
   packages are required.
3. On Windows, double-click [run.bat](run.bat) for the student edition.
   To try the prefilled teacher edition, double-click
   [run_teacher.bat](run_teacher.bat).

You can also open a terminal in the extracted folder and run:

```sh
python main.py
python main.py --teacher
```

## Work through the three stages

| Stage | What to do | What appears after completion |
| --- | --- | --- |
| **1. Paper modelling** | Use a 12 cm model window and a 4 cm board. Predict and measure the shadow height at 60° and 30°. Enter both measurements in model centimetres and click **Record measurements**. | Two animated bars display the recorded heights. Select **Next** to continue. |
| **2. Digital modelling** | Complete `shade_fraction` so it returns the fraction of the window in shadow. Click **Run tests**. | The side views show the geometry. Drag the board-length slider to compare the two angles. |
| **3. Find a design** | Complete `choose_board`. Test the candidate lengths 0, 20, 40, 60 and 80 cm against both seasonal targets, then return the shortest passing length. Click **Run tests**. | The app shows the recommendation and unlocks the 3D classroom, side view and slider. Compare other lengths to explain the trade-off. |

Select **Replay** to replay the current stage's animation after completion.
If you change verified work, complete that stage again to unlock its controls.

## How to read the simulation

Blue on the window shows shadow. Yellow shows the window area in direct light
and the illustrative patch of light on the classroom floor. The season cards
show the current percentages and fixed targets. The slider controls the length
being explored, while the feedback card shows the recommendation after the
search tests pass.

The interactive views use the app's reference model. The test runner executes
student functions separately and checks their outputs before unlocking controls.
Progress is held for the current session. Run only trusted classroom code.

## Optional extension

After passing Find a design, open **A day of sunlight** and implement
`sun_angles`. The returned altitude and azimuth values power both curved
time controls after the tests pass. Drag either arc to compare the seasons
from 08:00 to 16:00. The angles follow a simplified classroom model, and
the horizontal overhang is treated as wide enough to ignore side leakage.
