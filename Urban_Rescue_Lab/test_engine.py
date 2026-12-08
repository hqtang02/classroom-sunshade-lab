import unittest

from engine import LOCATIONS, assess_path, HOMES, ORIGINS, make_city, optimum, to_cell
from worker import check


class LabTests(unittest.TestCase):
    def setUp(self):
        points = {name: (east // 100, north // 100)
                  for name, (east, north) in LOCATIONS.items()}
        self.city = make_city(points)
        self.start = to_cell(*points["Hospital"])
        self.target = to_cell(*points["Estate C"])

    def test_coordinate_transform(self):
        self.assertEqual(to_cell(0, 0), (10, 0))
        self.assertEqual(to_cell(10, 10), (0, 10))
        self.assertEqual(self.city[7][4], 0)
        self.assertEqual(self.city[6][3], 1)

    def test_all_journeys_are_reachable_and_vary_in_distance(self):
        steps = {
            optimum(self.city, to_cell(*(m // 100 for m in LOCATIONS[origin])),
                    to_cell(*(m // 100 for m in LOCATIONS[estate])))
            for origin in ORIGINS for estate in HOMES
        }
        self.assertNotIn(None, steps)
        self.assertGreater(len(steps), 1)

    def test_alternative_optimal_paths(self):
        board = [[1, 1], [1, 1]]
        for middle in ((0, 1), (1, 0)):
            self.assertTrue(assess_path(board, (0, 0), (1, 1),
                                        [(0, 0), middle, (1, 1)])[0])

    def test_edge_cases(self):
        self.assertTrue(assess_path([[1, 0, 1]], (0, 0), (0, 2), None)[0])
        self.assertTrue(assess_path([[1]], (0, 0), (0, 0), [(0, 0)])[0])
        self.assertFalse(assess_path([[1, 0, 1]], (0, 0), (0, 2), [(0, 0), (0, 2)])[0])

    def test_constant_validator_fails(self):
        result = check({"stage": 2, "city": self.city,
                        "code": "def is_valid_move(city, row, col): return True"})
        self.assertFalse(result["passed"])

    def test_correct_validator_passes(self):
        result = check({"stage": 2, "city": self.city, "code":
                        "def is_valid_move(city, row, col):\n"
                        "    return 0 <= row < len(city) and 0 <= col < len(city[row]) and city[row][col] > 0"})
        self.assertTrue(result["passed"])


if __name__ == "__main__":
    unittest.main()

