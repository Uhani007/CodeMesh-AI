"""Basic, evidence-based security review.

Uses simple, well-understood regex/AST patterns. We only report what the
code actually contains — no speculative AI claims. Each finding carries a
severity, file, line and a plain-english explanation.
"""
import re
from dataclasses import dataclass

# Dangerous dependencies (name -> reason). Checked against requirements files.
DANGEROUS_DEPENDENCIES = {
    "pycrypto": "Unmaintained crypto library with known vulnerabilities; use 'cryptography'.",
    "telnetlib": "Telnet transmits credentials in plaintext.",
}

# (rule, severity, compiled regex, explanation)
_PATTERNS = [
    (
        "hardcoded_secret",
        "high",
        re.compile(
            r"""(?i)(secret|password|passwd|api[_-]?key|token|access[_-]?key)\s*"""
            r"""[:=]\s*['"][^'"\s]{6,}['"]"""
        ),
        "Possible hardcoded secret/credential assigned in source code.",
    ),
    (
        "aws_access_key",
        "high",
        re.compile(r"AKIA[0-9A-Z]{16}"),
        "Looks like a hardcoded AWS access key id.",
    ),
    (
        "eval_usage",
        "high",
        re.compile(r"\beval\s*\("),
        "Use of eval() can execute arbitrary code and is dangerous with untrusted input.",
    ),
    (
        "exec_usage",
        "high",
        re.compile(r"\bexec\s*\("),
        "Use of exec() can execute arbitrary code.",
    ),
    (
        "shell_injection",
        "medium",
        re.compile(r"subprocess\.[a-zA-Z_]+\([^)]*shell\s*=\s*True"),
        "subprocess call with shell=True may allow command injection.",
    ),
    (
        "insecure_yaml_load",
        "medium",
        re.compile(r"yaml\.load\s*\((?![^)]*Loader)"),
        "yaml.load without a safe Loader can execute arbitrary code; use yaml.safe_load.",
    ),
    (
        "pickle_load",
        "medium",
        re.compile(r"pickle\.loads?\s*\("),
        "pickle can execute arbitrary code when loading untrusted data.",
    ),
    (
        "verify_disabled",
        "medium",
        re.compile(r"verify\s*=\s*False"),
        "TLS certificate verification is disabled (verify=False).",
    ),
    (
        "debug_true",
        "low",
        re.compile(r"(?i)debug\s*=\s*True"),
        "Debug mode appears enabled; ensure it is disabled in production.",
    ),
]

# Skip obvious placeholders to reduce false positives.
_PLACEHOLDER = re.compile(r"(?i)(change[-_ ]?me|example|your[-_ ]?key|xxx+|placeholder|dummy)")


@dataclass
class Finding:
    rule: str
    severity: str
    line: int
    explanation: str


def scan_source(source: str) -> list[Finding]:
    findings: list[Finding] = []
    for lineno, line in enumerate(source.splitlines(), start=1):
        if line.lstrip().startswith("#"):
            continue
        for rule, severity, pattern, explanation in _PATTERNS:
            if pattern.search(line):
                if rule in ("hardcoded_secret", "api_key") and _PLACEHOLDER.search(line):
                    continue
                findings.append(Finding(rule, severity, lineno, explanation))
    return findings


def scan_dependencies(source: str) -> list[Finding]:
    findings: list[Finding] = []
    for lineno, raw in enumerate(source.splitlines(), start=1):
        name = re.split(r"[<>=!~\[ ]", raw.strip(), 1)[0].lower()
        if name in DANGEROUS_DEPENDENCIES:
            findings.append(
                Finding("dangerous_dependency", "medium", lineno, DANGEROUS_DEPENDENCIES[name])
            )
    return findings
