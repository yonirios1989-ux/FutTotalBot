import unittest
from hoopr_scoring import normalize_game
class HoopRTest(unittest.TestCase):
    def test_game(self):
        plays=[dict(game_id="g",period_number=q,type_text="End Period",scoring_play=False) for q in range(1,5)]
        plays.append(dict(game_id="g",period_number=1,type_text="Jump Shot",scoring_play=True,shooter_player_id=7,score_value=3,id="1"))
        boxes=[dict(game_id="g",athlete_id=7,did_not_play=False,points=3,three_point_field_goals_made=1,free_throws_made=0)]
        r=normalize_game(plays,boxes)
        self.assertEqual(len(r["rows"]),1)
        self.assertEqual(r["rows"][0]["PTS"],3)
        with self.assertRaises(ValueError): normalize_game(plays[1:],boxes)
