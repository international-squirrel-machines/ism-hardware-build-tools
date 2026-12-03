"""Compare the geometry represented by ISM's KiCad 8 Gerber layers."""

from collections import Counter
import re


STATEMENT = re.compile(r"%([^%]+)%|([^*%\s][^*%]*)\*")
APERTURE = re.compile(r"ADD(\d+)(.+)")
SELECTION = re.compile(r"D(\d+)")
POINT = re.compile(r"(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D(01|02|03)")


def geometry(data):
    """Resolve modal state and aperture IDs before comparing dark geometry."""
    file_state = set()
    coordinate_declarations = {}
    macros = {}
    apertures = {}
    aperture_attributes = {}
    object_attributes = {}
    objects = Counter()
    active_aperture = None
    position = (0, 0)
    interpolation = "G01"
    region = None
    ended = False

    text = data.decode("ascii")
    cursor = 0
    for match in STATEMENT.finditer(text):
        if text[cursor:match.start()].strip():
            raise ValueError("unparsed Gerber data")
        cursor = match.end()
        attribute, command = match.groups()
        if ended:
            raise ValueError("Gerber commands follow the end marker")
        if attribute is not None:
            attribute = "".join(attribute.splitlines()).removesuffix("*")
            if attribute.startswith("TF.CreationDate,"):
                continue
            if attribute.startswith(("FS", "MO")):
                kind = attribute[:2]
                if kind in coordinate_declarations or apertures or objects or region is not None:
                    raise ValueError(f"duplicate or late Gerber coordinate declaration: {kind}")
                coordinate_declarations[kind] = attribute
                file_state.add(attribute)
            elif attribute.startswith("TF.") or attribute == "LPD":
                file_state.add(attribute)
            elif attribute.startswith("AM"):
                name, body = attribute[2:].split("*", maxsplit=1)
                if name in macros:
                    raise ValueError(f"duplicate Gerber macro: {name}")
                macros[name] = body
            elif (definition := APERTURE.fullmatch(attribute)) is not None:
                number, shape = definition.groups()
                if int(number) in apertures:
                    raise ValueError(f"duplicate Gerber aperture: {number}")
                macro_name = shape.split(",", maxsplit=1)[0]
                apertures[int(number)] = (
                    shape, macros.get(macro_name), tuple(sorted(aperture_attributes.items())),
                )
            elif attribute.startswith(("TA.", "TO.")):
                key, _, value = attribute[3:].partition(",")
                selected_attributes = aperture_attributes if attribute.startswith("TA.") else object_attributes
                selected_attributes[key] = value
            elif attribute == "TD":
                aperture_attributes.clear()
                object_attributes.clear()
            else:
                raise ValueError(f"unsupported ISM Gerber parameter: {attribute}")
            continue

        if command.startswith("G04"):
            continue
        if command in ("G01", "G02", "G03"):
            interpolation = command
        elif command == "G75":
            file_state.add(command)
        elif command == "G36" and region is None:
            region = []
        elif command == "G37" and region:
            objects["region", tuple(region), tuple(sorted(object_attributes.items()))] += 1
            region = None
        elif command == "M02" and region is None:
            ended = True
        elif (selection := SELECTION.fullmatch(command)) is not None:
            active_aperture = apertures[int(selection.group(1))]
        elif (point := POINT.fullmatch(command)) is not None:
            x, y, i, j, operation = point.groups()
            end = (position[0] if x is None else int(x), position[1] if y is None else int(y))
            attributes = tuple(sorted(object_attributes.items()))
            if operation == "01":
                path = (interpolation, position, end, int(i or 0), int(j or 0))
                if region is not None:
                    region.append(path)
                elif active_aperture is not None:
                    objects["stroke", path, active_aperture, attributes] += 1
                else:
                    raise ValueError("Gerber stroke has no active aperture")
            elif operation == "02" and region is not None:
                region.append(("move", end))
            elif operation == "03":
                if active_aperture is None or region is not None:
                    raise ValueError("invalid Gerber flash")
                objects["flash", end, active_aperture, attributes] += 1
            position = end
        else:
            raise ValueError(f"unsupported ISM Gerber command: {command}")
    if not ended or "LPD" not in file_state or len(coordinate_declarations) != 2 or text[cursor:].strip():
        raise ValueError("incomplete or unsupported Gerber file")
    return file_state, objects
