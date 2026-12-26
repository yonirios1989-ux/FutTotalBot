"""Synthetic fixtures only; live provider verification is separate."""
import datetime as dt
import json
import unittest
from unittest.mock import patch, Mock
from nba_hoopr import FIELDS, normalize, fetch
from nba_historicos import summarize


def fixture(**changes):
    row = {value: 1 for value in FIELDS.values()}
    row.update(athlete_id=123, season=2025, season_type=2,
               did_not_play=False, game_id=456, game_date="2025-01-01",
               minutes=30, points=20)
    row.update(changes)
    return row


class HoopRContract(unittest.TestCase):
    def test_normalize_and_cutoff(self):
        rows = normalize([fixture()], 123, 2025)
        self.assertEqual(rows[0]["Game_ID"], "456")
        self.assertEqual(summarize(rows, "puntos", 19.5, dt.date(2025, 1, 2))["5"]["hits"], 1)
        self.assertEqual(summarize(rows, "puntos", 19.5, dt.date(2025, 1, 1))["5"]["valid"], 0)

    def test_reject_wrong_identity_or_non_regular_game(self):
        for changes in ({"athlete_id": 999}, {"season": 2024},
                        {"season_type": 3}, {"did_not_play": True}, {"game_id": None}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                normalize([fixture(**changes)], 123, 2025)

    def test_empty_data_fails_closed(self):
        with self.assertRaises(RuntimeError):
            normalize([], 123, 2025)

    @patch("nba_hoopr.subprocess.run")
    def test_fetch_explicit_season_and_id(self, run):
        run.return_value = Mock(stdout=json.dumps([fixture()]))
        self.assertEqual(len(fetch(123, ["2024-25", "2024-25"])), 1)
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0][-2:], ["2025", "123"])
        self.assertTrue(run.call_args.kwargs["check"])

    @patch("nba_hoopr.subprocess.run")
    def test_invalid_season_never_invokes_provider(self, run):
        with self.assertRaises(ValueError):
            fetch(123, ["2024-26"])
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
