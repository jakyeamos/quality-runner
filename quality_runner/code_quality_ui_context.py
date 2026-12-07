"""Syntax context for collection-state heuristics; no application code is executed."""

from collections.abc import Iterator

import tree_sitter_typescript
from tree_sitter import Language, Node, Parser

_FUNCTIONS = {"function_declaration", "function_expression", "arrow_function", "method_definition"}


def _walk(node: Node) -> Iterator[Node]:
    pending = [node]
    while pending:
        current = pending.pop()
        yield current
        pending.extend(reversed(current.named_children))


def _text(node: Node) -> str:
    return (node.text or b"").decode("utf-8")


def _literal_slots(node: Node) -> bool:
    # Only proven fixed literals are exempt. Unknown expressions remain candidates.
    return node.type == "array" and all(
        child.type in {"number", "string", "true", "false", "null", "comment"}
        for child in node.named_children
    )


def _owner(node: Node) -> Node:
    current = node
    owner = node
    # Render callbacks inherit their component's state branches. Stop at the
    # program boundary so a sibling component cannot supply those branches.
    while current.parent is not None:
        if current.type in _FUNCTIONS:
            owner = current
        current = current.parent
    return owner if owner is not node else current


def _fixed_slots(receiver: Node) -> bool:
    if _literal_slots(receiver):
        return True
    if receiver.type != "identifier":
        return False
    # Resolve the nearest lexical declaration, respecting parameter shadowing.
    name = _text(receiver)
    current = receiver.parent
    while current is not None:
        if current.type in _FUNCTIONS:
            parameters = current.child_by_field_name("parameters")
            if parameters and any(_text(n) == name for n in _walk(parameters)):
                return False
        if current.type in {"statement_block", "program"}:
            for declaration in current.named_children:
                if declaration.type not in {"lexical_declaration", "variable_declaration"}:
                    continue
                for binding in declaration.named_children:
                    target = binding.child_by_field_name("name")
                    value = binding.child_by_field_name("value")
                    if target is not None and _text(target) == name:
                        return (
                            _text(declaration).startswith("const ")
                            and value is not None
                            and _literal_slots(value)
                            and _only_mapped(current, name)
                        )
        current = current.parent
    return False


def _only_mapped(scope: Node, name: str) -> bool:
    # An escaped/aliased literal may be mutated elsewhere. Exempt only bindings
    # whose uses are direct maps; uncertain uses keep the collection warning.
    for node in _walk(scope):
        if node.type != "identifier" or _text(node) != name:
            continue
        parent = node.parent
        if parent is None:
            return False
        if parent.type == "variable_declarator" and parent.child_by_field_name("name") == node:
            continue
        if parent.type == "member_expression" and parent.child_by_field_name("object") == node:
            prop = parent.child_by_field_name("property")
            call = parent.parent
            if (
                prop is not None
                and _text(prop) == "map"
                and call is not None
                and call.type == "call_expression"
                and call.child_by_field_name("function") == parent
            ):
                continue
        return False
    return True


def collection_maps(text: str) -> list[tuple[int, str, str]] | None:
    """Return map line, receiver, and owning function; None preserves parse fallback."""
    root = Parser(Language(tree_sitter_typescript.language_tsx())).parse(text.encode()).root_node
    if root.has_error:
        return None
    maps: list[tuple[int, str, str]] = []
    for node in _walk(root):
        if node.type != "call_expression":
            continue
        function = node.child_by_field_name("function")
        if function is None or function.type != "member_expression":
            continue
        prop = function.child_by_field_name("property")
        receiver = function.child_by_field_name("object")
        if prop is None or _text(prop) != "map" or receiver is None:
            continue
        if _fixed_slots(receiver) or _text(receiver).startswith("Array.from("):
            continue
        maps.append((node.start_point.row + 1, _text(receiver), _text(_owner(node))))
    return maps
