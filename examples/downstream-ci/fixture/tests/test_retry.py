import unittest

from retry import retry_delay


class RetryDelayTests(unittest.TestCase):
    def test_first_attempt_waits_one_second(self) -> None:
        self.assertEqual(retry_delay(1), 1)

    def test_delays_double_for_each_attempt(self) -> None:
        self.assertEqual([retry_delay(attempt) for attempt in (1, 2, 3, 4)], [1, 2, 4, 8])


if __name__ == "__main__":
    unittest.main()
