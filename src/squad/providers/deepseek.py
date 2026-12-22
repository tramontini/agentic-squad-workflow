from ..integrations.process import execute
from ..validation.contracts import valid


def invoke(tree, prompt, timeout, command):
    if not valid(command):
        raise ValueError("Set developer to a nonempty command array")
    request = tree.parent / "request.md"
    request.write_text(prompt)
    return execute([*command, str(request)], tree, timeout=timeout)
