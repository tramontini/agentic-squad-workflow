import json
import re

from .process import execute


def commit_message(spec, task_id, attempt):
    if attempt > 1:
        return f"fix: address validation feedback for task #{task_id}"
    message = json.loads(spec).get("commit")
    if isinstance(message, str) and re.fullmatch(
        r"(feat|fix|chore|docs|test|refactor|perf|build|ci|style)(?:\([a-z0-9_-]+\))?: [A-Za-z][ -~]{2,70}",
        message,
    ):
        return message
    return f"chore: apply requested changes for task #{task_id}"


class Worktree:
    def __init__(self, tree, branch):
        self.tree, self.branch = tree, branch

    def create(self, root, base):
        if not self.tree.exists():
            execute(
                ["git", "worktree", "add", "-b", self.branch, str(self.tree), base],
                root,
            )

    def git(self, *args):
        return execute(["git", *args], self.tree)

    def check_head(self, sha):
        if (
            self.git("rev-parse", "HEAD") != sha
            or self.git("status", "--porcelain")
            or self.git("branch", "--show-current") != self.branch
        ):
            raise ValueError("HEAD, branch or files changed. Check the worktree.")

    def commit(self, expected, subject):
        if (
            self.git("branch", "--show-current") != self.branch
            or self.git("rev-parse", "HEAD") != expected
        ):
            raise ValueError("Developer changed the Git reference")
        if self.git("status", "--porcelain"):
            self.git("add", "-A")
            self.git("commit", "-m", subject)
        return self.git("rev-parse", "HEAD")
