"""Select optional skills and checklists without truncating mandatory task data."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOPICS = {
    "go": r"golang|go\.mod|\w+\.go|go (?:api|service|backend)|(?:em|in|using) go",
    "python": r"python|pytest|django|fastapi|\w+\.py",
    "typescript": r"typescript|tsx?|tsconfig",
    "react": r"react(?![ -]native)",
    "react-native": r"react[ -]native",
    "nextjs": r"next\.?js",
    "expo": r"expo",
    "terraform": r"terraform|\w+\.tf",
    "gcp": r"gcp|google cloud|cloud run|pub/sub",
    "firebase": r"firebase|firestore",
    "postgresql": r"postgres(?:ql)?|psql",
    "bigquery": r"bigquery|big query",
    "payments": r"payments?|pagamentos?|refunds?|chargebacks?|pix|settlement|estorno",
    "financial-operations": r"financial|financeiro|balances?|saldo|ledger|rounding|arredondamento|recebíveis|antecipação|currency|monetary",
    "authentication": r"auth(?:entication|orization)?|oauth|sessions?|login|autenticação|permissões|jwt",
}
SIGNALS = {
    "go.mod": "go",
    "pyproject.toml": "python",
    "requirements.txt": "python",
    "tsconfig.json": "typescript",
    "firebase.json": "firebase",
    "main.tf": "terraform",
    "next.config.js": "nextjs",
}
DEPS = {
    "react": "react",
    "react-native": "react-native",
    "next": "nextjs",
    "typescript": "typescript",
    "expo": "expo",
    "firebase": "firebase",
    "pg": "postgresql",
    "@google-cloud/bigquery": "bigquery",
}
RULES = {
    "api": (
        "qa developer reviewer architect",
        r"api|http|endpoint|rest|graphql|webhook",
    ),
    "frontend": (
        "qa developer reviewer documenter",
        r"ui|frontend|browser|react(?![ -]native)|nextjs|interface",
    ),
    "mobile": (
        "qa developer reviewer documenter",
        r"mobile|ios|android|expo|react-native",
    ),
    "database": (
        "qa developer reviewer architect",
        r"database|sql|postgresql|bigquery|migration|banco de dados",
    ),
    "performance": (
        "architect developer reviewer",
        r"performance|latency|slow|lento|batch|pagination|query",
    ),
    "architecture": (
        "architect reviewer",
        r"architecture|refactor|module|service|arquitetura",
    ),
    "authorization": (
        "security qa reviewer developer",
        r"tenant|access|authentication|permission|role|acesso",
    ),
    "privacy": (
        "security documenter developer",
        r"privacy|sensitive|personal|pii|lgpd|credential|payments|authentication",
    ),
    "regression": (
        "coordinator developer qa reviewer",
        r"bug|fix|regression|corrigir|retry",
    ),
    "migration": (
        "architect developer reviewer documenter",
        r"migration|migrate|upgrade|migração|breaking",
    ),
    "example": (
        "architect coordinator developer qa",
        r"duplicate|duplicado|idempotency|idempotência",
    ),
}


def matches(pattern, text):
    """Match complete terms without treating substrings as stack signals."""
    return bool(re.search(r"(?<!\w)(?:" + pattern + r")(?!\w)", text, re.IGNORECASE))


def detect(tree):
    """Read root manifests and dependency names without following symlinks."""
    found = {
        name
        for path, name in SIGNALS.items()
        if (tree / path).is_file() and not (tree / path).is_symlink()
    }
    manifest = tree / "package.json"
    if (
        manifest.is_file()
        and not manifest.is_symlink()
        and manifest.stat().st_size < 512000
    ):
        try:
            data = json.loads(manifest.read_text())
            if isinstance(data, dict):
                for key in ("dependencies", "devDependencies", "peerDependencies"):
                    deps = data.get(key)
                    if isinstance(deps, dict):
                        found.update(DEPS[d] for d in deps if d in DEPS)
        except (OSError, ValueError):
            pass
    if "react-native" in found:
        found.discard("react")
    return found


def project_skills(home, cfg):
    """Resolve explicitly configured local notes without accepting arbitrary paths."""
    skills = cfg.get("project_skills", {})
    if not isinstance(skills, dict):
        raise TypeError("Use a project_skills table")
    result = {}
    for name, terms in skills.items():
        if not re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", name) or name in TOPICS:
            raise ValueError(f"Choose a unique lowercase skill name: {name}")
        if (
            not isinstance(terms, list)
            or not terms
            or not all(isinstance(t, str) and t.strip() for t in terms)
        ):
            raise ValueError(f"Set trigger words for {name}")
        path = home / "skills" / name / "SKILL.md"
        if (
            not path.is_file()
            or path.resolve() != home.resolve() / "skills" / name / "SKILL.md"
        ):
            raise ValueError(f"Create a local skill file at {path} without symlinks")
        result[path] = terms
    return result


class Context:
    """Build deterministic role-specific guidance for one checked-out task."""

    def __init__(self, tree, task, cfg, home):
        """Prioritize explicit task topics over ambient project signals."""
        self.home = home
        self.limit = cfg.get("context_chars", 6000)
        if type(self.limit) is not int or self.limit < 0:
            raise ValueError("context_chars must be a nonnegative integer")
        self.task = task
        self.local = [
            path
            for path, terms in project_skills(home, cfg).items()
            if any(matches(re.escape(term), task) for term in terms)
        ]
        explicit = {key for key, pattern in TOPICS.items() if matches(pattern, task)}
        if re.search(r"\bGo\b(?! to\b)", task):
            explicit.add("go")
        if "payments" in explicit:
            explicit.add("financial-operations")
        ambient = detect(tree)
        # Follow task-named packages only, never scan unrelated subprojects.
        for token in re.findall(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_.-]+)+", task):
            folder = tree
            for part in token.split("/")[:6]:
                if part in {".", ".."}:
                    break
                folder = folder / part
                if folder.is_symlink() or not folder.is_dir():
                    break
                ambient.update(detect(folder))
        if "react-native" in explicit or "react-native" in ambient:
            ambient.discard("react")
        disabled = set(cfg.get("disabled_skills", []))
        explicit -= disabled
        ambient -= disabled
        self.primary = sorted(
            explicit,
            key=lambda key: (
                key not in {"payments", "authentication", "financial-operations"},
                key,
            ),
        )
        self.extra = sorted(ambient - explicit)
        self.memory = ""
        memory = home / "memory.md"
        if (
            memory.is_file()
            and not memory.is_symlink()
            and memory.stat().st_size <= 4 * self.limit
        ):
            text = memory.read_text().strip()
            if len(text) <= self.limit:
                self.memory = text

    def select(self, role):
        """Fit whole relevant sections into the optional character allowance."""
        if not self.limit:
            return ""
        topics = self.task + " " + " ".join(self.primary + self.extra)
        checks = [
            key
            for key, (roles, pattern) in RULES.items()
            if role in roles.split() and matches(pattern, topics)
        ]
        names = list(self.primary)
        if role in {"architect", "developer", "reviewer", "qa"}:
            names.extend(self.extra)
        paths = [ROOT / "agents" / "checklists" / (key + ".md") for key in checks]
        sections = list(self.local)
        for name in names:
            path = ROOT / "skills" / name / "SKILL.md"
            if name in self.primary:
                sections.append(path)
            else:
                paths.append(path)
        if role in {"developer", "coordinator", "reviewer", "qa"}:
            for name in names:
                note = self.home / "lessons" / (name + ".md")
                if note.is_file() and not note.is_symlink():
                    paths.append(note)
        remaining = self.limit - (len(self.memory) if role == "architect" else 0)
        result = ""
        for path in sections + paths:
            if path.stat().st_size > 4 * self.limit:
                continue
            content = path.read_text().strip()
            if path.name == "SKILL.md":
                content = content.split("---", 2)[-1].strip()
            chunk = "\n\n" + content
            if len(result) + len(chunk) <= remaining:
                result += chunk
        return result
