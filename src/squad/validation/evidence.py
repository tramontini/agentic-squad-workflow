import json
import time


def record(folder, sha, logs, reports):
    evidence = json.dumps(
        {"sha": sha, "tests": logs, "reports": reports}, ensure_ascii=False, indent=2
    )
    (folder / f"{sha}-{time.time_ns()}.json").write_text(evidence)
