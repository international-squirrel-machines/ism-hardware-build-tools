"""Canonicalize ordering and generated UUIDs in the simple ISM KiCad boards."""

import re
from itertools import count
from uuid import NAMESPACE_OID, uuid5


TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+')
UUID = re.compile(r'"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"')
BOARD_OBJECTS = {
    "footprint", "segment", "via", "arc", "zone", "gr_arc", "gr_circle",
    "gr_curve", "gr_line", "gr_poly", "gr_rect", "gr_text", "gr_text_box",
}
FOOTPRINT_OBJECTS = {
    "fp_arc", "fp_circle", "fp_curve", "fp_line", "fp_poly", "fp_rect",
    "fp_text", "fp_text_box", "pad", "zone",
}


def render(node):
    if node is None:
        return ""
    if isinstance(node, list):
        return "(" + " ".join(render(item) for item in node) + ")"
    return node


def parse(text):
    stack = [[]]
    cursor = 0
    for match in TOKEN.finditer(text):
        if text[cursor:match.start()].strip():
            raise ValueError("unparsed PCB data")
        cursor = match.end()
        token = match.group()
        if token == "(":
            node = []
            stack[-1].append(node)
            stack.append(node)
        elif token == ")":
            if len(stack) == 1:
                raise ValueError("unexpected closing parenthesis in PCB")
            stack.pop()
        else:
            stack[-1].append(token)
    if text[cursor:].strip() or len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("invalid KiCad PCB file")
    board = stack[0][0]
    if not isinstance(board, list) or not board or board[0] != "kicad_pcb":
        raise ValueError("invalid KiCad PCB root")
    return board


def normalize(node, declared):
    for child in node:
        if not isinstance(child, list):
            if UUID.fullmatch(child):
                raise ValueError("board contains a UUID reference outside a UUID declaration")
            continue
        if child and child[0] in ("uuid", "tstamp"):
            if len(child) != 2 or not UUID.fullmatch(child[1]) or child[1] in declared:
                raise ValueError("duplicate or invalid board UUID declaration")
            declared.add(child[1])
            child[1] = None
        else:
            normalize(child, declared)
    unordered = {"kicad_pcb": BOARD_OBJECTS, "footprint": FOOTPRINT_OBJECTS}.get(node[0] if node else None, ())
    slots = [index for index, item in enumerate(node) if isinstance(item, list) and item and item[0] in unordered]
    sorted_items = sorted((node[index] for index in slots), key=render)
    for index, item in zip(slots, sorted_items):
        node[index] = item


def assign_uuids(node, counter):
    for index, child in enumerate(node):
        if child is None:
            node[index] = f'"{uuid5(NAMESPACE_OID, str(next(counter)))}"'
        elif isinstance(child, list):
            assign_uuids(child, counter)


def canonical_board(text):
    board = parse(text)
    normalize(board, set())
    assign_uuids(board, count())
    return "(" + board[0] + "\n" + "\n".join(render(child) for child in board[1:]) + "\n)\n"
