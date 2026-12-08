# Urban Rescue Lab

Urban Rescue Lab is a Python and Tkinter classroom simulator for Secondary 3–4
students. Learners plan rescue routes from a hospital or fire station to five
housing estates on a city grid. They use a paper map to model the city, then
write and test Python code that finds the shortest route around buildings and
a road closure.

The grid allows four directions of travel, and each step covers 100 m.
The dashboard reports the selected stations and estates, the number of steps
and the shortest distance in metres.

## Start the app

1. Download the project using **Code → Download ZIP** on GitHub and extract it.
2. Use Python 3.8 or later with Tkinter. No third-party packages are required.
3. On Windows, double-click [run.bat](run.bat). You can also open a terminal in
   the extracted folder and run:

   ```shell
   python main.py
   ```

## Work through the three stages

1. **Paper Modelling.** Open [Blank_Grid.html](Blank_Grid.html) in a browser
   and print at actual size (100%). Check that the grid is 10 cm wide. Plot
   the locations at a scale of 1:10,000, enter their x and y coordinates in
   the app, and click **Check coordinates**.
2. **Digital Modelling.** Translate paper coordinates into array indices
   using row = 10 − y and column = x. Complete the function that checks
   whether a cell is inside the grid and open to travel. Click **Run tests**
   to check your implementation.
3. **Shortest Path.** Implement breadth-first search (BFS) and click
   **Run tests**. Once all ten station-to-estate journeys and the edge cases
   pass, click **Hospital** or **Fire Station**, then click a housing estate.
   The map draws the returned route and the dashboard reports its length.
   To compare stations, select the other station and click the same estate.

## Teaching materials and tests

The [teacher notes](Teacher_Notes.md) contain the two-lesson plan, classroom
preparation steps and assessment prompts. Run `python -m unittest -v` from
the project folder to check the engine.

Work stays in memory for the current session. Run only trusted classroom
code. The timed worker process is not a security sandbox.
