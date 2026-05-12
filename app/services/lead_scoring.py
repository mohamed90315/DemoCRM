from db import (
    count_activities_for_customer,
    count_behavior_for_customer,
    count_files_for_customer,
    count_notifications_for_customer,
    get_customer_by_id,
    upsert_lead_score,
)


# Calculate a simple lead score from customer signals.
def calculate_lead_score(
    status: str,
    files_count: int,
    activities_count: int,
    behavior_count: int,
    notifications_count: int,
) -> tuple[int, str]:
    score = 50
    if status == "lead":
        score += 20
    elif status == "active":
        score += 10
    elif status == "inactive":
        score -= 20

    score += min(files_count * 5, 20)
    score += min(activities_count * 3, 15)
    score += min(behavior_count * 2, 10)
    score += min(notifications_count * 2, 10)

    score = max(0, min(100, score))
    reason = (
        f"status={status}, files={files_count}, activities={activities_count}, "
        f"behavior={behavior_count}, reminders={notifications_count}"
    )
    return score, reason


# Update and persist lead score for a customer.
def update_lead_score_for_customer(customer_id: int) -> int:
    customer = get_customer_by_id(customer_id)
    if not customer:
        return 0
    _id, _name, _phone, _email, status, _industry_id = customer
    files_count = count_files_for_customer(customer_id)
    activities_count = count_activities_for_customer(customer_id)
    behavior_count = count_behavior_for_customer(customer_id)
    notifications_count = count_notifications_for_customer(customer_id)
    score, reason = calculate_lead_score(
        status or "active",
        files_count,
        activities_count,
        behavior_count,
        notifications_count,
    )
    upsert_lead_score(customer_id, score, reason)
    return score
