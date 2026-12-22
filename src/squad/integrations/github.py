"""Read GitHub issues and publish reviewed branches as draft pull requests."""

from .process import execute


def issue(root, number):
    """Fetch an issue title and body as JSON through the GitHub CLI."""
    return execute(["gh", "issue", "view", str(number), "--json", "title,body"], root)


def publish(tree, branch, sha):
    """Push the specified commit to origin and open a draft pull request."""
    execute(["git", "push", "origin", sha + ":refs/heads/" + branch], tree)
    return execute(["gh", "pr", "create", "--draft", "--head", branch, "--fill"], tree)
