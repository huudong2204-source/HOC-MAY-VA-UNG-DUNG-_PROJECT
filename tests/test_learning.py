import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.learning import q_learning_select, predict_route_times, train_random_forest

class LearningTests(unittest.TestCase):
    def setUp(self):
        self.routes = [
            {"id": 0, "distance_km": 5.0, "base_min": 12.0, "duration_min": 12.0,
             "delay_min": 0.0, "effective_min": 12.0},
            {"id": 1, "distance_km": 7.0, "base_min": 16.0, "duration_min": 16.0,
             "delay_min": 0.0, "effective_min": 16.0},
        ]
    def test_random_forest_split_and_metrics(self):
        trained = train_random_forest()
        m = trained["metrics"]
        self.assertEqual((m["train_percent"], m["validation_percent"], m["test_percent"]), (70, 15, 15))
        self.assertGreater(m["test_mae_min"], 0)
        self.assertGreater(m["test_rmse_min"], 0)
    def test_random_forest_predicts_each_route(self):
        predictions, _ = predict_route_times(self.routes, [])
        self.assertEqual(len(predictions), 2)
        self.assertTrue(all(p["rf_predicted_min"] > 0 for p in predictions))
    def test_q_learning_returns_existing_route_id_and_curve(self):
        result = q_learning_select(self.routes, [], episodes=120, seed=1)
        self.assertIn(result["selected_id"], [0, 1])
        self.assertEqual(result["episodes"], 120)
        self.assertTrue(result["reward_curve"])
        self.assertEqual(result["current_state"], "normal")

if __name__ == "__main__":
    unittest.main()
