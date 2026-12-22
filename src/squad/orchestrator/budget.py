"""Track estimated provider spending for each task."""

import math


def rate(cfg, provider):
    """Read a nonnegative estimate with compatibility for legacy price keys."""
    legacy = {"codex": "gpt_usd", "script": "deepseek_usd"}
    value = cfg.get(provider + "_usd", cfg.get(legacy.get(provider)))
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
        raise ValueError(f"Set a nonnegative estimate for {provider}_usd")
    return value


def reserve(task, cfg, *providers):
    """Charge estimated calls only when their total fits the remaining budget."""
    cost = round(task.row()["cost"] + sum(rate(cfg, p) for p in providers), 6)
    if cost > rate(cfg, "budget"):
        raise ValueError("Estimated budget exhausted")
    task.save(cost=cost)
