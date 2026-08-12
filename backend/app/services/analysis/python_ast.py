"""Python source parsing using the standard library `ast` module.

Extracts top-level and nested functions, classes and imports. No AI is
used here — everything comes from real parsing of the file content.
"""
import ast
from dataclasses import dataclass, field


@dataclass
class ParsedEntity:
    name: str
    start_line: int
    end_line: int


@dataclass
class ParsedModule:
    functions: list[ParsedEntity] = field(default_factory=list)
    classes: list[ParsedEntity] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    error: str | None = None


def _end_line(node: ast.AST, fallback: int) -> int:
    return getattr(node, "end_lineno", None) or fallback


def parse_python(source: str) -> ParsedModule:
    result = ParsedModule()
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        result.error = f"SyntaxError: {exc.msg} (line {exc.lineno})"
        return result

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result.functions.append(
                ParsedEntity(node.name, node.lineno, _end_line(node, node.lineno))
            )
        elif isinstance(node, ast.ClassDef):
            result.classes.append(
                ParsedEntity(node.name, node.lineno, _end_line(node, node.lineno))
            )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                result.imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                result.imports.append(node.module)

    # De-duplicate imports while preserving order.
    seen: set[str] = set()
    result.imports = [m for m in result.imports if not (m in seen or seen.add(m))]
    return result
