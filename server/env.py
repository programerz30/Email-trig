# env.py - The main Email Triage Environment
# This implements the OpenEnv spec: reset(), step(), state()

from pydantic import BaseModel
from typing import Optional, Any
import random
from data import SAMPLE_EMAILS
from tasks import TASKS, get_grader


# ─────────────────────────────────────────────
# SHARED CLAMP
# ─────────────────────────────────────────────

def _clamp(value) -> float:
    """Guarantee value is STRICTLY between 0.0 and 1.0 (exclusive)."""
    v = float(value)
    if v <= 0.0:
        return 0.0001
    if v >= 1.0:
        return 0.9999
    return round(v, 4)


# ─────────────────────────────────────────────
# PYDANTIC MODELS
# ─────────────────────────────────────────────

class EmailObservation(BaseModel):
    email_id:         str
    subject:          str
    sender:           str
    body:             str
    task_description: str
    step_number:      int
    last_reward:      float   # always strictly between 0 and 1
    message:          str


class EmailAction(BaseModel):
    text: str


class StepResult(BaseModel):
    observation: EmailObservation
    reward:      float
    done:        bool
    info:        dict


class ResetResult(BaseModel):
    observation: EmailObservation


# ─────────────────────────────────────────────
# MAIN ENVIRONMENT CLASS
# ─────────────────────────────────────────────

class EmailTriageEnv:
    def __init__(self, task_name: str = "task1_categorize"):
        if task_name not in TASKS:
            raise ValueError(f"Unknown task: {task_name}. Choose from: {list(TASKS.keys())}")

        self.task_name    = task_name
        self.task_config  = TASKS[task_name]
        self.grader       = get_grader(task_name)

        self.current_step      = 0
        self.current_email     = None
        self.done              = False
        self.cumulative_reward = _clamp(0.01)
        self.rewards_history   = []
        self.attempts          = []

    def _pick_email(self):
        email_id = random.choice(self.task_config["email_ids"])
        return next(e for e in SAMPLE_EMAILS if e["id"] == email_id)

    def _make_observation(self, message: str = "") -> EmailObservation:
        last_reward = self.rewards_history[-1] if self.rewards_history else _clamp(0.01)
        return EmailObservation(
            email_id         = self.current_email["id"],
            subject          = self.current_email["subject"],
            sender           = self.current_email["sender"],
            body             = self.current_email["body"],
            task_description = self.task_config["description"],
            step_number      = self.current_step,
            last_reward      = last_reward,
            message          = message or "Read the email carefully and respond as instructed.",
        )

    def reset(self) -> ResetResult:
        self.current_step      = 0
        self.done              = False
        self.cumulative_reward = _clamp(0.01)
        self.rewards_history   = []
        self.attempts          = []
        self.current_email     = self._pick_email()

        obs = self._make_observation(
            message=(
                f"New episode started. Task: {self.task_config['difficulty'].upper()}. "
                f"You have {self.task_config['max_steps']} steps."
            )
        )
        return ResetResult(observation=obs)

    def step(self, action: EmailAction) -> StepResult:
        if self.done:
            obs = self._make_observation(message="Episode is already done. Call reset() to start again.")
            return StepResult(observation=obs, reward=_clamp(0.01), done=True, info={"error": "episode_done"})

        self.current_step += 1
        agent_text = action.text.strip()
        self.attempts.append(agent_text)

        # ── Grade ────────────────────────────────────────────────────────────
        try:
            reward = self.grader(agent_text, self.current_email["id"])
            if reward is None or not isinstance(reward, (int, float)):
                reward = 0.0
        except Exception:
            reward = 0.0

        # Penalty for empty/very short response
        if len(agent_text) < 3:
            reward = float(reward) - 0.2

        # Step penalty for slow progress
        max_steps   = self.task_config["max_steps"]
        step_penalty = 0.0
        if self.current_step > max_steps // 2:
            step_penalty = 0.05 * (self.current_step - max_steps // 2)
        reward = float(reward) - step_penalty

        # ── Clamp STRICTLY between 0 and 1 ──────────────────────────────────
        reward = _clamp(reward)

        self.rewards_history.append(reward)
        self.cumulative_reward = _clamp(self.cumulative_reward + reward)

        # Success threshold at 0.89 — leaves room below 1.0
        is_success   = reward >= 0.89
        out_of_steps = self.current_step >= max_steps
        self.done    = is_success or out_of_steps

        if is_success:
            message = f"Excellent! Score: {reward}. Task completed successfully!"
        elif out_of_steps:
            message = f"Out of steps. Final score: {reward}. Better luck next time."
        elif reward > 0.5:
            message = f"Good attempt! Score: {reward}. Try to improve further."
        elif reward > 0.01:
            message = f"Partial credit: {reward}. Review the task instructions and try again."
        else:
            message = "Your response was not in the correct format. Please re-read the instructions."

        obs = self._make_observation(message=message)

        return StepResult(
            observation=obs,
            reward=reward,
            done=self.done,
            info={
                "step":              self.current_step,
                "cumulative_reward": _clamp(self.cumulative_reward),
                "success":           is_success,
                "agent_response":    agent_text,
            },
        )

    def state(self) -> dict:
        return {
            "task_name":         self.task_name,
            "difficulty":        self.task_config["difficulty"],
            "current_step":      self.current_step,
            "max_steps":         self.task_config["max_steps"],
            "done":              self.done,
            "cumulative_reward": _clamp(self.cumulative_reward),
            "rewards_history":   self.rewards_history,
            "current_email_id":  self.current_email["id"] if self.current_email else None,
        }
