"""Core ML/RL components for the TrafficMind AI course project.

Random Forest is a supervised-regression baseline trained on explicitly
synthetic examples. Q-Learning is a tabular agent trained in a simplified
traffic-state simulator. Neither component uses live traffic observations.
"""
from __future__ import annotations
import math
import random
from functools import lru_cache

FEATURES = ["distance_km", "base_min", "incident_count", "severity_sum", "incident_delay_min"]
TRAFFIC_STATES = ("normal", "moderate", "severe")
TRANSITIONS = {
    "normal": (0.65, 0.30, 0.05),
    "moderate": (0.20, 0.60, 0.20),
    "severe": (0.08, 0.32, 0.60),
}

def _synthetic_training_data(n=3000, seed=42):
    """Create reproducible educational data; not real-world traffic records."""
    rng = random.Random(seed)
    X, y = [], []
    for _ in range(n):
        distance = rng.uniform(0.5, 40.0)
        speed = rng.uniform(15.0, 55.0)
        base = distance / speed * 60.0
        count = rng.randint(0, 5)
        severity_sum = sum(rng.randint(1, 3) for _ in range(count))
        delay = max(0.0, severity_sum * rng.uniform(1.8, 3.8))
        target = base + delay + rng.gauss(0, max(0.3, base * 0.035))
        X.append([distance, base, count, severity_sum, delay])
        y.append(max(0.1, target))
    return X, y

@lru_cache(maxsize=1)
def train_random_forest():
    try:
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import mean_absolute_error, mean_squared_error
    except ImportError as exc:
        raise RuntimeError("Chưa cài scikit-learn. Hãy chạy pip install -r requirements.txt.") from exc

    X, y = _synthetic_training_data()
    # 70% train, 15% validation, 15% test. Keep test isolated.
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, random_state=42
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, random_state=42
    )

    # Select a small set of model settings using validation MAE only.
    candidates = [
        {"n_estimators": 100, "max_depth": 10, "min_samples_leaf": 2},
        {"n_estimators": 160, "max_depth": 12, "min_samples_leaf": 2},
        {"n_estimators": 200, "max_depth": 14, "min_samples_leaf": 1},
    ]
    best_model, best_val_mae, best_params = None, float("inf"), None
    for params in candidates:
        candidate = RandomForestRegressor(
            **params, random_state=42, n_jobs=-1
        )
        candidate.fit(X_train, y_train)
        val_pred = candidate.predict(X_val)
        val_mae = mean_absolute_error(y_val, val_pred)
        if val_mae < best_val_mae:
            best_model, best_val_mae, best_params = candidate, val_mae, params

    # Refit the selected configuration on Train + Validation.
    X_fit, y_fit = X_train + X_val, y_train + y_val
    model = RandomForestRegressor(**best_params, random_state=42, n_jobs=-1)
    model.fit(X_fit, y_fit)
    test_pred = model.predict(X_test)
    return {
        "model": model,
        "metrics": {
            "train_samples": len(X_train), "validation_samples": len(X_val),
            "test_samples": len(X_test), "total_samples": len(X),
            "train_percent": 70, "validation_percent": 15, "test_percent": 15,
            "validation_mae_min": round(best_val_mae, 3),
            "test_mae_min": round(mean_absolute_error(y_test, test_pred), 3),
            "test_rmse_min": round(math.sqrt(mean_squared_error(y_test, test_pred)), 3),
            "selected_params": best_params,
            "dataset_note": "Dữ liệu tổng hợp mô phỏng theo quy tắc; không phải dữ liệu giao thông thực tế."
        }
    }

def _features(route, incidents, traffic_state="normal"):
    distance = max(0.0, float(route.get("distance_km") or 0))
    base = max(0.0, float(route.get("base_min", route.get("duration_min", 0)) or 0))
    count = len(incidents)
    severity_sum = sum(max(1, min(3, int(i.get("severity", 2)))) for i in incidents)
    base_delay = max(0.0, float(route.get("delay_min", 0) or 0))
    multiplier = {"normal": 1.0, "moderate": 1.35, "severe": 1.8}[traffic_state]
    return [distance, base, count, severity_sum, base_delay * multiplier]

def predict_route_times(routes, incidents, traffic_state="normal", model=None):
    trained = train_random_forest()
    model = model or trained["model"]
    predictions = []
    for route in routes:
        x = [_features(route, incidents, traffic_state)]
        pred = max(0.1, float(model.predict(x)[0]))
        predictions.append({"route_id": route.get("id"), "rf_predicted_min": round(pred, 2)})
    return predictions, trained["metrics"]

def q_learning_select(routes, incidents, rf_model=None, episodes=12000,
                      alpha=0.15, gamma=0.85, epsilon=0.25, seed=17):
    """Q-Learning over traffic-condition states and route-choice actions.

    Each episode represents a sequence of trips under changing simulated
    traffic conditions. Actions are candidate routes; reward is the negative
    Random-Forest-predicted travel time under the current simulated condition.
    """
    if not routes:
        return {"selected_id": None, "episodes": 0, "learned": False}
    trained = train_random_forest()
    model = rf_model or trained["model"]
    rng = random.Random(seed)
    actions = [r["id"] for r in routes]
    by_id = {r["id"]: r for r in routes}
    q = {state: {action: 0.0 for action in actions} for state in TRAFFIC_STATES}
    # Precompute model estimates for every route under each simulated state.
    costs = {}
    for state in TRAFFIC_STATES:
        for route in routes:
            pred = float(model.predict([_features(route, incidents, state)])[0])
            costs[(state, route["id"])] = max(0.1, pred)

    state = "normal"
    episode_rewards = []
    for episode in range(episodes):
        # Reduce exploration gradually so the policy can settle on the best
        # route for each simulated traffic state.
        epsilon_now = max(0.03, epsilon * (1.0 - episode / max(1, episodes)))
        if rng.random() < epsilon_now:
            action = rng.choice(actions)
        else:
            # Break equal-Q ties using the Random Forest estimate, not route ID.
            action = max(actions, key=lambda a: (q[state][a], -costs[(state, a)]))
        reward = -costs[(state, action)]
        probs = TRANSITIONS[state]
        next_state = rng.choices(TRAFFIC_STATES, weights=probs, k=1)[0]
        next_best = max(q[next_state].values())
        q[state][action] += alpha * (
            reward + gamma * next_best - q[state][action]
        )
        episode_rewards.append(reward)
        state = next_state

    current_state = _current_traffic_state(incidents)
    selected = max(actions, key=lambda a: (q[current_state][a], -costs[(current_state, a)]))
    ranked = [
        {"route_id": rid, "q_value": round(q[current_state][rid], 3),
         "rf_predicted_min": round(costs[(current_state, rid)], 2)}
        for rid in actions
    ]
    ranked.sort(key=lambda x: x["q_value"], reverse=True)
    # Moving average of episode rewards is useful for a learning-curve plot.
    window = 50
    reward_curve = [
        round(sum(episode_rewards[max(0, i-window+1):i+1]) /
              len(episode_rewards[max(0, i-window+1):i+1]), 3)
        for i in range(0, len(episode_rewards), window)
    ]
    return {
        "selected_id": selected, "episodes": episodes, "learned": True,
        "current_state": current_state, "q_values": ranked,
        "mean_reward": round(sum(episode_rewards)/len(episode_rewards), 3),
        "reward_curve": reward_curve,
        "note": "Q-Learning học lựa chọn tuyến qua các trạng thái giao thông mô phỏng (bình thường, vừa, nghiêm trọng); phần thưởng là âm của thời gian Random Forest dự đoán. Chưa sử dụng dữ liệu giao thông trực tiếp."
    }

def current_traffic_state(incidents):
    """Return the simulated traffic state used by both RF and Q-Learning."""
    return _current_traffic_state(incidents)


def _current_traffic_state(incidents):
    severity = sum(max(1, min(3, int(i.get("severity", 2)))) for i in incidents)
    if severity >= 6:
        return "severe"
    if severity >= 2:
        return "moderate"
    return "normal"
