# Classroom Sunshade Lab

This desktop app supports a two-lesson STEM activity about designing a
horizontal board above a classroom window. Summer and winter are simulated
at 60° and 30°. The 3D classroom has a cutaway view with walls, floor, furniture and a window.
The preview shows window shadow and a simplified patch of direct light on the
floor. Switch to Side view to check the geometry. The floor patch is illustrative.

- Double-click run.bat for the student edition.
- Double-click run_teacher.bat for the teacher test edition with prefilled
  measurements and reference code.
- Python 3.8 or later with Tkinter is required. No pip packages are needed.

Record physical measurements from the 12 cm window model. In the digital
stage, complete and test the shadow function. In the design stage, search the
candidate board lengths for the shortest one that meets both targets.
The preview slider is a reference model for exploring individual lengths.
The app displays the algorithm recommendation after the student code passes.

Student Python runs in a timed subprocess. Use trusted classroom code.
Work remains in the current session.
