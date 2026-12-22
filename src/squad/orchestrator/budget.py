def reserve(task, cfg, *models):
    cost = round(task.row()["cost"] + sum(cfg[m + "_usd"] for m in models), 6)
    if cost > cfg["budget_usd"]:
        raise ValueError("Estimated budget exhausted")
    task.save(cost=cost)
