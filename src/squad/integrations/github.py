from .process import execute


def issue(root, number):
    return execute(["gh", "issue", "view", str(number), "--json", "title,body"], root)


def publish(tree, branch, sha):
    execute(["git", "push", "origin", sha + ":refs/heads/" + branch], tree)
    return execute(["gh", "pr", "create", "--draft", "--head", branch, "--fill"], tree)
