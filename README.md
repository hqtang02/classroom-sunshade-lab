# Urban Rescue Lab

On Windows double-click run.bat, or run python main.py with Python 3.8+
and Tkinter. No additional packages are required.

1. **Paper Modelling.** Print Blank_Grid.html at 100% and confirm that the
   grid is 10 cm wide. Plot the locations at 1:10,000 and enter the coordinates.
2. **Digital Modelling.** Convert the paper coordinates to row and column
   indices and implement the movement check. Buildings and the road closure
   block movement. Each north, south, east or west move covers 100 m.
3. **Shortest Path.** Implement BFS and pass all ten city journeys and the
   edge cases. Click Hospital or Fire Station, then an estate. The dashboard
   displays the selected endpoints, steps and distance from the student route.

Run python -m unittest -v to test the engine. Work stays in memory for the
current session. Run only trusted classroom code. The timed worker process
is not a security sandbox.
