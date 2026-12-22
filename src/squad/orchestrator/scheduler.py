"""Dispatch queued tasks with bounded concurrency."""

from concurrent import futures


def start(ids, workers, job):
    """Run queued jobs in parallel and report whether all succeeded."""
    with futures.ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(lambda number: job(number).run("start"), ids))
    return all(results)
