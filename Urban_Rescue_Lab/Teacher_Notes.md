# Urban Rescue Lab — Teacher Notes

## Learners and preparation

Designed for Secondary 3–4 learners who have used Python functions,
conditionals and loops. Allow two 45-minute lessons. Print Blank_Grid.html
at 100% and check the grid measures 10 cm across. Provide rulers and pencils.
Check that run.bat opens the student version on classroom computers.

## Lesson 1 — Paper and digital modelling (45 minutes)

- 5 min. Introduce the simulated city and ask how a vehicle can reach an estate
  when some grid points are blocked.
- 15 min. Students plot sites using the 1:10,000 scale. Check that they divide
  each distance in metres by 100 to obtain the grid coordinate. Have them
  explain the east and north axes before entering their answers in the app.
- 20 min. Translate paper coordinates (x, y) into array indices
  (row, col) = (10 - y, x). Students write the movement validator and test
  open cells, blocked cells and out-of-bounds indices.
- 5 min. Ask each student to explain why checking bounds before indexing
  matters in Python.

## Lesson 2 — Shortest paths and comparison (45 minutes)

- 5 min. Review legal moves and the 100 m distance per move.
- 10 min. Trace a breadth-first search on a small grid. Record the queue and
  parent of each newly discovered cell.
- 20 min. Students implement and run their BFS tests. Use the feedback to
  discuss unreachable destinations and identical start and end points.
- 10 min. Each student selects both response stations in turn for the same
  estate, records the two distances and explains which is shorter. Ask for
  one simplifying assumption, such as fixed obstacles or equal-length moves.

## Support and assessment

For students who need support, supply a partially completed queue trace and
ask them to predict the next cell before running the code. For extension,
ask students to change the order in which neighbours are checked and explain
why the route may change while its shortest distance stays the same.

Collect one scaled coordinate with working, one explanation of a movement
test and one route comparison using dashboard evidence. If learners count
both ends as steps, ask them to count the links between successive points.
The Fire Station to Estate C journey is three moves, or 300 m.
