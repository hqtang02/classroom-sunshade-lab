"""Classroom map and independent checks for submitted functions."""
from heapq import heappop, heappush

SIZE = 11
ORIGINS = ("Hospital", "Fire Station")
HOMES = tuple(f"Estate {letter}" for letter in "ABCDE")
LOCATIONS = {
    "Hospital": (100, 200), "Fire Station": (900, 700),
    "Estate A": (200, 800), "Estate B": (400, 500), "Estate C": (800, 900),
    "Estate D": (700, 300), "Estate E": (500, 100),
    "Building A": (400, 300), "Building B": (500, 600), "Road Closure": (700, 800),
}
BLOCKED = {"Building A", "Building B", "Road Closure"}
DIRECTIONS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def to_cell(x, y):
    return SIZE - 1 - y, x


def make_city(coordinates):
    city = [[1] * SIZE for _ in range(SIZE)]
    for name in BLOCKED:
        row, col = to_cell(*coordinates[name])
        city[row][col] = 0
    return city


def allowed(city, row, col):
    return 0 <= row < len(city) and 0 <= col < len(city[row]) and city[row][col] > 0


def neighbours(city, cell):
    row, col = cell
    for dr, dc in DIRECTIONS:
        next_cell = row + dr, col + dc
        if allowed(city, *next_cell):
            yield next_cell


def optimum(city, start, target, weighted=False):
    if not allowed(city, *start) or not allowed(city, *target):
        return None
    pending = [(0, start)]
    best = {start: 0}
    while pending:
        cost, cell = heappop(pending)
        if cost != best[cell]:
            continue
        if cell == target:
            return cost
        for row, col in neighbours(city, cell):
            total = cost + (city[row][col] if weighted else 1)
            if total < best.get((row, col), float("inf")):
                best[row, col] = total
                heappush(pending, (total, (row, col)))
    return None


def metrics(city, path):
    return len(path) - 1, sum(city[row][col] for row, col in path[1:])


def assess_path(city, start, target, result, weighted=False):
    best = optimum(city, start, target, weighted)
    if result is None or (type(result) in (list, tuple) and not result):
        return best is None, "No route returned.", None
    if type(result) not in (list, tuple):
        return False, "Return a list of (row, col) pairs.", None
    path = []
    for pair in result:
        if (type(pair) not in (list, tuple) or len(pair) != 2
                or any(type(value) is not int for value in pair)
                or not allowed(city, *pair)):
            return False, "A route cell is invalid, outside the map or blocked.", None
        path.append(tuple(pair))
    if path[0] != start or path[-1] != target:
        return False, "The route must start at the origin and end at the target.", None
    if any(b not in neighbours(city, a) for a, b in zip(path, path[1:])):
        return False, "Every move must be one cell north, south, east or west.", None
    steps, cost = metrics(city, path)
    passed = (cost if weighted else steps) == best
    objective = "time" if weighted else "step count"
    status = "optimal" if passed else "not optimal"
    return passed, f"Valid route · {steps} steps · time {cost} · {objective} {status}.", path
