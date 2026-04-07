from __future__ import annotations

import random
from typing import Dict, List, Tuple


class BanditService:
    def __init__(self, epsilon: float = 0.05) -> None:
        self.epsilon = epsilon
        self.policy_id = "vw-cb-v1"
        self.actions = ["A0", "A1", "A2", "A3", "A4"]

    def choose_action(self, context: Dict[str, str]) -> Tuple[str, float]:
        if random.random() < self.epsilon:
            action = random.choice(self.actions)
            return action, self.epsilon / len(self.actions)

        # Deterministic baseline policy before live VW updates.
        device = context.get("device_type", "desktop")
        if device == "mobile":
            action = "A2"
        else:
            action = "A1"
        propensity = 1.0 - self.epsilon + (self.epsilon / len(self.actions))
        return action, propensity

    def lambda_for_action(self, action: str) -> float:
        mapping = {"A0": 1.0, "A1": 0.7, "A2": 0.5, "A3": 0.4, "A4": 0.3}
        return mapping.get(action, 0.7)
