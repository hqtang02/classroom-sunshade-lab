"""Teaching model and reference checks for the classroom sunshade lab."""
import contextlib
import io
import json
import math
import sys

HEIGHT = 120
ANGLES = (60, 30)
LENGTHS = (0, 20, 40, 60, 80)
SUMMER_MIN = 0.50
WINTER_MIN = 0.75

MODEL_ANSWER = """def shade_fraction(window_height, board_length, angle_deg):
    shadow = board_length * math.tan(math.radians(angle_deg))
    return min(window_height, shadow) / window_height
"""
SEARCH_ANSWER = """def choose_board(lengths, height, summer_angle, winter_angle,
                 summer_min, winter_min):
    passing = []
    for length in lengths:
        summer = shade_fraction(height, length, summer_angle)
        winter_light = 1 - shade_fraction(height, length, winter_angle)
        if summer >= summer_min and winter_light >= winter_min:
            passing.append(length)
    return min(passing) if passing else None
"""
MODEL_STARTER = """def shade_fraction(window_height, board_length, angle_deg):
    # Return the fraction of window height in shadow (0 to 1).
    # math is available. Convert degrees to radians.
    pass
"""
SEARCH_STARTER = """def choose_board(lengths, height, summer_angle, winter_angle,
                 summer_min, winter_min):
    # Use shade_fraction to check both targets for each length.
    # Return the shortest passing length, or None if none passes.
    pass
"""


DAY_HOURS = tuple(8 + tick / 2 for tick in range(17))
SUN_STARTER = """def sun_angles(hour, noon_altitude):
    # Return (altitude, azimuth) in degrees.
    # altitude = noon_altitude * sin(pi * (hour - 6) / 12)
    # azimuth = (hour - 12) * 13.75; negative = morning
    pass
"""
SUN_ANSWER = """def sun_angles(hour, noon_altitude):
    altitude = noon_altitude * math.sin(math.pi * (hour - 6) / 12)
    return altitude, (hour - 12) * 13.75
"""


def daylight_checks(fn):
    angles = []
    failed = []
    for hour in DAY_HOURS:
        pair = []
        for noon in ANGLES:
            altitude, azimuth = fn(hour, noon)
            expected_altitude = noon * math.sin(math.pi * (hour - 6) / 12)
            if not (math.isclose(altitude, expected_altitude, abs_tol=1e-6)
                    and math.isclose(azimuth, (hour - 12) * 13.75, abs_tol=1e-6)):
                failed.append(hour)
            pair.append((float(altitude), float(azimuth)))
        angles.append(pair)
    if failed:
        hour = failed[0]
        return {"passed": False, "messages": [f"Check {int(hour):02d}:{int(hour % 1 * 60):02d}. "
                                               "Return altitude first, then azimuth."]}
    return {"passed": True, "angles": angles, "messages": ["Both seasons passed at all time points."]}


def shade_fraction(height, length, angle):
    return min(1, length * math.tan(math.radians(angle)) / height)


def run_checks(request):
    namespace = {"math": math}
    exec(request["code"], namespace)
    if request["stage"] == 3:
        return daylight_checks(namespace["sun_angles"])
    if request["stage"] == 1:
        fn = namespace["shade_fraction"]
        cases = [
            ("Summer model", (12, 4, 60)),
            ("Winter model", (12, 4, 30)),
            ("No board", (120, 0, 60)),
            ("Full shadow", (120, 100, 60)),
            ("Different window height", (150, 45, 45)),
            ("Horizontal light", (120, 40, 0)),
        ]
        results = [
            (label, math.isclose(fn(*args), shade_fraction(*args), abs_tol=1e-6))
            for label, args in cases
        ]
        answer = None
    else:
        fn = namespace["choose_board"]
        cases = [
            ("Classroom candidates", LENGTHS, SUMMER_MIN, WINTER_MIN, 40),
            ("Unsorted candidates", (60, 45, 40, 20), .5, .75, 40),
            ("No passing length", (0, 20, 60), .5, .75, None),
            ("Empty candidates", (), .5, .75, None),
            ("Changed targets", LENGTHS, .8, .7, 60),
        ]
        results = [
            (label, fn(list(lengths), HEIGHT, *ANGLES, summer, winter) == expected)
            for label, lengths, summer, winter, expected in cases
        ]
        answer = 40 if all(passed for _, passed in results) else None
    return {
        "passed": all(passed for _, passed in results),
        "messages": [f"{'PASS' if passed else 'FAIL'}  {label}" for label, passed in results],
        "answer": answer,
    }


if __name__ == "__main__":
    try:
        request = json.load(sys.stdin)
        with contextlib.redirect_stdout(io.StringIO()):
            response = run_checks(request)
    except Exception as error:
        response = {"passed": False, "messages": [f"{type(error).__name__}: {error}"]}
    print(json.dumps(response))
