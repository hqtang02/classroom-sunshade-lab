"""Run trusted classroom code in a separate process."""
import contextlib
import copy
import io
import json
import sys
from collections import deque

from engine import allowed, assess_path


def check(request):
    stage = request["stage"]
    city = request["city"]
    namespace = {"deque": deque}
    exec(compile(request["code"], "<student code>", "exec"), namespace)
    if stage == 2:
        move = namespace["is_valid_move"]
        boards = [("Class map", city), ("Small test map", [[1, 0, 3], [1, 1, 0]])]
        messages = []
        results = []
        for label, board in boards:
            errors = []
            width = len(board[0])
            for row in range(-1, len(board) + 1):
                for col in range(-1, width + 1):
                    expected = allowed(board, row, col)
                    actual = move(copy.deepcopy(board), row, col)
                    if actual is not expected:
                        errors.append(f"({row}, {col}) should return {expected}")
            results.append(not errors)
            detail = "pass" if not errors else f"{len(errors)} wrong: {errors[0]}"
            messages.append(f"{label}: {detail}")
        return {"passed": all(results), "messages": messages, "path": None}

    function = namespace["find_shortest_path"]
    routes = {}
    messages = []
    results = []
    for origin, destinations in request["journeys"].items():
        routes[origin] = {}
        for destination, (start, target) in destinations.items():
            start, target = tuple(start), tuple(target)
            result = function(copy.deepcopy(city), start, target)
            passed, detail, path = assess_path(city, start, target, result)
            results.append(passed)
            routes[origin][destination] = path
            if not passed:
                messages.append(f"FAIL · {origin} to {destination}: {detail}")
    if all(results):
        messages.append(f"PASS · All {len(results)} city journeys")
    cases = [
        ("Unreachable", [[1, 0, 1]], (0, 0), (0, 2)),
        ("Same start and target", [[1]], (0, 0), (0, 0)),
        ("Wall with an opening", [[1, 0, 1], [1, 0, 1], [1, 1, 1]], (0, 0), (0, 2)),
        ("Blocked target", [[1, 0]], (0, 0), (0, 1)),
    ]
    for label, board, start, target in cases:
        result = function(copy.deepcopy(board), start, target)
        passed, detail, _ = assess_path(board, start, target, result)
        results.append(passed)
        messages.append(f"{'PASS' if passed else 'FAIL'} · {label}: {detail}")
    passed = all(results)
    return {"passed": passed, "messages": messages, "routes": routes if passed else {}}



class LimitedOutput(io.StringIO):
    def write(self, message):
        room = max(0, 1000 - self.tell())
        super().write(message[:room])
        return len(message)


if __name__ == "__main__":
    captured = LimitedOutput()
    try:
        with contextlib.redirect_stdout(captured), contextlib.redirect_stderr(captured):
            response = check(json.load(sys.stdin))
    except BaseException as error:
        response = {"passed": False, "path": None,
                    "messages": [f"{type(error).__name__}: {str(error)[:500]}"]}
    if captured.getvalue():
        response["messages"].append("Student output: " + captured.getvalue())
    print(json.dumps(response))

