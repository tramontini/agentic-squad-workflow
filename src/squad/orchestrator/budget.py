"""Track estimated model spending for each task."""


def reserve(task, cfg, *models):
    """Charge estimated calls only if their total fits the remaining budget."""
    cost = round(task.row()["cost"] + sum(cfg[m + "_usd"] for m in models), 6)
    if cost > cfg["budget_usd"]:
        raise ValueError("Estimated budget exhausted")
    task.save(cost=cost)
