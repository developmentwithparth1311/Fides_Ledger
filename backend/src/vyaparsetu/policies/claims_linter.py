from __future__ import annotations

import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from vyaparsetu.policies.loader import ClaimsPolicyConfig, load_claims_policy

INLINE_ALLOW_RE = re.compile(r"claims-lint:\s*allow\[([a-z0-9_,-]+)\]", re.IGNORECASE)
SCANNABLE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".md", ".txt", ".html"}


@dataclass(frozen=True, slots=True)
class ClaimViolation:
    file_path: str
    line_no: int
    rule_id: str
    matched_text: str
    suggestion: str


def _is_allowlisted(
    line: str,
    rule_id: str,
    allowlist_regexes: list[re.Pattern[str]],
) -> bool:
    inline = INLINE_ALLOW_RE.search(line)
    if inline is not None:
        allowed_rules = {token.strip().lower() for token in inline.group(1).split(",")}
        if rule_id.lower() in allowed_rules:
            return True
    return any(regex.search(line) is not None for regex in allowlist_regexes)


def lint_text(
    text: str,
    *,
    file_path: str = "<memory>",
    policy: ClaimsPolicyConfig | None = None,
) -> list[ClaimViolation]:
    active_policy = policy or load_claims_policy()
    compiled_rules = [
        (rule, re.compile(rule.pattern, re.IGNORECASE)) for rule in active_policy.forbidden_rules
    ]
    allowlist_regexes = [
        re.compile(pattern, re.IGNORECASE) for pattern in active_policy.allowlist_patterns
    ]

    violations: list[ClaimViolation] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for rule, regex in compiled_rules:
            match = regex.search(line)
            if match is None:
                continue
            if _is_allowlisted(line, rule.rule_id, allowlist_regexes):
                continue
            violations.append(
                ClaimViolation(
                    file_path=file_path,
                    line_no=line_no,
                    rule_id=rule.rule_id,
                    matched_text=match.group(0),
                    suggestion=rule.suggestion,
                )
            )
    return violations


def _iter_files(paths: Iterable[Path]) -> Iterable[Path]:
    for path in paths:
        if path.is_file():
            yield path
        elif path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_file() and child.suffix.lower() in SCANNABLE_SUFFIXES:
                    if "node_modules" in child.parts or "dist" in child.parts:
                        continue
                    yield child


def lint_paths(
    paths: Iterable[Path],
    *,
    policy: ClaimsPolicyConfig | None = None,
) -> list[ClaimViolation]:
    active_policy = policy or load_claims_policy()
    violations: list[ClaimViolation] = []
    for file_path in _iter_files(paths):
        content = file_path.read_text(encoding="utf-8")
        violations.extend(lint_text(content, file_path=str(file_path), policy=active_policy))
    return violations


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    repo_root = Path(__file__).resolve().parents[4]
    targets = (
        [Path(arg) for arg in args]
        if args
        else [
            repo_root / "frontend" / "src",
            repo_root / "docs",
            repo_root / "README.md",
        ]
    )
    existing_targets = [target for target in targets if target.exists()]
    violations = lint_paths(existing_targets)
    if violations:
        for violation in violations:
            print(
                f"{violation.file_path}:{violation.line_no}: "
                f"[{violation.rule_id}] prohibited phrase '{violation.matched_text}'. "
                f"{violation.suggestion}",
                file=sys.stderr,
            )
        return 1
    print(f"Claims lint passed ({len(existing_targets)} target(s) checked).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
