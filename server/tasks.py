# tasks.py - Defines the 3 tasks and how they are graded
# Task 1 (Easy): Categorize the email
# Task 2 (Medium): Categorize + set priority
# Task 3 (Hard): Categorize + priority + write a reply

from data import SAMPLE_EMAILS, VALID_CATEGORIES


# ─────────────────────────────────────────────
# SHARED CLAMP — used by every grader
# ─────────────────────────────────────────────

def _clamp(value) -> float:
    """
    Guarantee return value is STRICTLY between 0.0 and 1.0 (exclusive).
    - <= 0.0  →  0.0001
    - >= 1.0  →  0.9999
    """
    v = float(value)
    if v <= 0.0:
        return 0.0001
    if v >= 1.0:
        return 0.9999
    return round(v, 4)


# ─────────────────────────────────────────────
# TASK DEFINITIONS
# ─────────────────────────────────────────────

TASKS = {
    "task1_categorize": {
        "name": "task1_categorize",
        "description": (
            "EASY TASK: Read the email and classify it into one of these categories: "
            "critical, billing, technical_support, feature_request, business, spam. "
            "Respond with ONLY the category name, nothing else."
        ),
        "difficulty": "easy",
        "max_steps": 3,
        "email_ids": ["email_001", "email_002", "email_003", "email_004"],
    },
    "task2_prioritize": {
        "name": "task2_prioritize",
        "description": (
            "MEDIUM TASK: Read the email and respond with BOTH the category AND priority. "
            "Category must be one of: critical, billing, technical_support, feature_request, business, spam. "
            "Priority must be a number from 1 (most urgent) to 5 (least urgent). "
            "Respond in this exact format: category=<category> priority=<number>"
        ),
        "difficulty": "medium",
        "max_steps": 5,
        "email_ids": ["email_001", "email_002", "email_005", "email_006", "email_008"],
    },
    "task3_full_triage": {
        "name": "task3_full_triage",
        "description": (
            "HARD TASK: Perform complete email triage. You must: "
            "1) Classify the email category, "
            "2) Assign a priority (1-5), "
            "3) Write a professional reply. "
            "Respond in this exact format:\n"
            "category=<category>\npriority=<number>\nreply=<your reply text>"
        ),
        "difficulty": "hard",
        "max_steps": 8,
        "email_ids": ["email_001", "email_002", "email_004", "email_006", "email_007", "email_008"],
    },
}


# ─────────────────────────────────────────────
# GRADER FUNCTIONS
# Every grader returns _clamp(score) so the
# result is always strictly between 0 and 1.
# Max achievable raw score per grader:
#   task1 → 0.95   (never reaches 1.0)
#   task2 → 0.45 + 0.45 = 0.90
#   task3 → 0.28 + 0.28 + 0.10 + 0.28 = 0.94
# ─────────────────────────────────────────────

def grade_task1(action_text: str, email_id: str) -> float:
    """Easy grader: correct category = 0.95, valid-but-wrong = 0.30, else 0.0001."""
    email_data = next((e for e in SAMPLE_EMAILS if e["id"] == email_id), None)
    if not email_data:
        return _clamp(0.0)

    action_lower = action_text.strip().lower()
    correct      = email_data["correct_category"]

    if correct in action_lower:
        return _clamp(0.95)           # exact match — high score, NOT 1.0

    for cat in VALID_CATEGORIES:
        if cat in action_lower:
            return _clamp(0.30)       # valid category but wrong one

    return _clamp(0.0)                # no valid category found → 0.0001


def grade_task2(action_text: str, email_id: str) -> float:
    """Medium grader: category (0.45) + priority (0.45) = max 0.90."""
    email_data = next((e for e in SAMPLE_EMAILS if e["id"] == email_id), None)
    if not email_data:
        return _clamp(0.0)

    score        = 0.0
    action_lower = action_text.strip().lower()
    correct_cat  = email_data["correct_category"]

    # Category (max 0.45)
    if correct_cat in action_lower:
        score += 0.45
    else:
        for cat in VALID_CATEGORIES:
            if cat in action_lower:
                score += 0.10
                break

    # Priority (max 0.45)
    import re
    correct_priority = email_data["correct_priority"]
    try:
        m = re.search(r'priority[=:\s]+(\d)', action_lower)
        if m:
            given = int(m.group(1))
            diff  = abs(given - correct_priority)
            if diff == 0:
                score += 0.45
            elif diff == 1:
                score += 0.25
            elif diff == 2:
                score += 0.10
    except Exception:
        pass

    return _clamp(score)


def grade_task3(action_text: str, email_id: str) -> float:
    """Hard grader: category (0.28) + priority (0.28) + reply (0.38) = max 0.94."""
    email_data = next((e for e in SAMPLE_EMAILS if e["id"] == email_id), None)
    if not email_data:
        return _clamp(0.0)

    import re
    score        = 0.0
    action_lower = action_text.strip().lower()
    correct_cat  = email_data["correct_category"]

    # Category (max 0.28)
    if correct_cat in action_lower:
        score += 0.28
    else:
        for cat in VALID_CATEGORIES:
            if cat in action_lower:
                score += 0.08
                break

    # Priority (max 0.28)
    correct_priority = email_data["correct_priority"]
    m = re.search(r'priority[=:\s]+(\d)', action_lower)
    if m:
        given = int(m.group(1))
        diff  = abs(given - correct_priority)
        if diff == 0:
            score += 0.28
        elif diff == 1:
            score += 0.18
        elif diff == 2:
            score += 0.08

    # Reply quality (max 0.38 = 0.10 length + 0.28 keywords)
    reply_m = re.search(r'reply[=:\s]+(.+)', action_lower, re.DOTALL)
    if reply_m:
        reply_text = reply_m.group(1)
        if len(reply_text.split()) >= 10:
            score += 0.10
        keywords       = email_data.get("correct_reply_keywords", [])
        matched        = sum(1 for kw in keywords if kw in reply_text)
        keyword_score  = (matched / max(len(keywords), 1)) * 0.28
        score         += keyword_score

    return _clamp(score)


def get_grader(task_name: str):
    """Returns the correct grader function for a task."""
    return {
        "task1_categorize":  grade_task1,
        "task2_prioritize":  grade_task2,
        "task3_full_triage": grade_task3,
    }.get(task_name)
