"""Compare exact oriented triangles in the source OpenSCAD ASCII STL files."""

from collections import Counter
from decimal import Decimal
from pathlib import Path
import sys


def vector(line, prefix):
    fields = line.split()
    if fields[:len(prefix)] != prefix or len(fields) != len(prefix) + 3:
        raise ValueError(f"invalid STL vector: {line}")
    value = tuple(Decimal(field) for field in fields[len(prefix):])
    if not all(component.is_finite() for component in value):
        raise ValueError(f"nonfinite STL vector: {line}")
    return value


def facets(path):
    lines = [line.strip() for line in path.read_text(encoding="ascii").splitlines() if line.strip()]
    if len(lines) < 9 or not lines[0].startswith("solid ") or not lines[-1].startswith("endsolid "):
        raise ValueError(f"expected a nonempty OpenSCAD ASCII STL: {path}")

    result = Counter()
    for index in range(1, len(lines) - 1, 7):
        normal, start, one, two, three, end, close = lines[index:index + 7]
        if (start, end, close) != ("outer loop", "endloop", "endfacet"):
            raise ValueError(f"invalid STL facet in {path} at line {index + 1}")
        vertices = tuple(vector(line, ["vertex"]) for line in (one, two, three))
        # Cyclic rotations preserve orientation. Reversed winding must differ.
        oriented = min(vertices[i:] + vertices[:i] for i in range(3))
        result[vector(normal, ["facet", "normal"]), oriented] += 1
    return result


if __name__ == "__main__":
    source, destination = map(Path, sys.argv[1:])
    before, after = facets(source), facets(destination)
    if before != after:
        raise SystemExit(f"Oriented STL geometry differs: {source.name}")
    print(f"Equivalent oriented STL geometry: {source.name} ({sum(before.values())} facets)")
