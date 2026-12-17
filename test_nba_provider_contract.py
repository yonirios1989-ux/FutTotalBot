"""Offline regression tests for the NBA provider's all-or-nothing contract."""
import sys
import types
import unittest
from unittest.mock import Mock, patch

import nba_historicos as nba


class ProviderContractTests(unittest.TestCase):
    def setUp(self):
        self.endpoint = Mock()
        module = types.ModuleType("nba_api.stats.endpoints.playergamelog")
        module.PlayerGameLog = self.endpoint
        self.modules = patch.dict(sys.modules, {module.__name__: module})
        self.modules.start()
        self.addCleanup(self.modules.stop)

    @staticmethod
    def response(rows):
        data = Mock()
        frame = Mock()
        frame.to_dict.return_value = rows
        data.get_data_frames.return_value = [frame]
        return data

    def test_empty_second_season_rejects_partial_history(self):
        self.endpoint.side_effect = [self.response([{"Game_ID": "1"}]), self.response([])]
        with self.assertRaisesRegex(RuntimeError, "historial incompleto"):
            nba.fetch(1, ["2024-25", "2025-26"])

    def test_duplicate_seasons_requested_once(self):
        self.endpoint.return_value = self.response([{"Game_ID": "1"}])
        self.assertEqual(nba.fetch(1, ["2024-25", "2024-25"]), [{"Game_ID": "1"}])
        self.endpoint.assert_called_once()

    def test_transient_timeout_recovers(self):
        from requests.exceptions import Timeout
        self.endpoint.side_effect = [Timeout(), self.response([{"Game_ID": "1"}])]
        with patch.object(nba.time, "sleep") as sleep:
            self.assertEqual(nba.fetch(1, ["2024-25"]), [{"Game_ID": "1"}])
        sleep.assert_called_once_with(1)

    def test_exhausted_retries_reject_partial_history(self):
        from requests.exceptions import Timeout
        self.endpoint.side_effect = [self.response([{"Game_ID": "1"}]), Timeout(), Timeout(), Timeout()]
        with patch.object(nba.time, "sleep"):
            with self.assertRaisesRegex(RuntimeError, "no disponible"):
                nba.fetch(1, ["2024-25", "2025-26"])
        self.assertEqual(self.endpoint.call_count, 4)


if __name__ == "__main__":
    unittest.main()
