"""Restore missing joint references in legacy Factory humanoid GLBs."""

import argparse
import json
import struct
from pathlib import Path


JSON_CHUNK = 0x4E4F534A
LIMB_BONES = {
    f"{side}-{limb}-mesh": tuple(f"{side}-{name}-bone" for name in names)
    for side in ("left", "right")
    for limb, names in (
        ("arm", ("shoulder", "elbow", "wrist")),
        ("leg", ("hip", "knee", "ankle")),
    )
}


def read_glb(data):
    if len(data) < 20:
        raise ValueError("Incomplete GLB header.")
    magic, version, size, json_size, kind = struct.unpack_from("<4sIIII", data)
    end = 20 + json_size
    if (magic, version, size, kind) != (b"glTF", 2, len(data), JSON_CHUNK):
        raise ValueError("Expected a glTF 2.0 binary file with a JSON first chunk.")
    if not json_size or json_size % 4 or end > size:
        raise ValueError("Invalid GLB JSON chunk length.")
    return json.loads(data[20:end]), data[end:]


def valid_index(index, items):
    return type(index) is int and 0 <= index < len(items)


def recover_limbs(document):
    nodes = document.get("nodes", [])
    skins = document.get("skins", [])
    accessors = document.get("accessors", [])
    owners = [[] for _ in skins]
    for node in nodes:
        if "skin" in node:
            index = node["skin"]
            if not valid_index(index, skins):
                raise ValueError(f"Invalid skin index {index!r} on a node.")
            owners[index].append(node)

    repairs = []
    for index, skin in enumerate(skins):
        joints = skin["joints"]
        if joints and all(valid_index(joint, nodes) for joint in joints):
            continue
        if len(owners[index]) != 1:
            raise ValueError(f"Skin {index}: expected one Factory limb mesh.")
        owner = owners[index][0]
        names = LIMB_BONES.get(owner.get("name"))
        matrices = skin.get("inverseBindMatrices")
        if (
            names is None
            or not valid_index(owner.get("mesh"), document.get("meshes", []))
            or len(joints) != len(names)
            or not valid_index(matrices, accessors)
            or accessors[matrices].get("count") != len(names)
            or accessors[matrices].get("type") != "MAT4"
            or accessors[matrices].get("componentType") != 5126
        ):
            raise ValueError(f"Skin {index}: unrecognized Factory limb or bind matrices.")

        # The Factory builder binds root, middle, and tip in chain order.
        recovered = []
        parent = owner
        for name, joint in zip(names, joints):
            children = parent.get("children", [])
            if len(children) != 1 or not valid_index(children[0], nodes):
                raise ValueError(f"Skin {index}: expected a single child named {name}.")
            child = children[0]
            parent = nodes[child]
            if child in recovered or parent.get("name") != name or "mesh" in parent:
                raise ValueError(f"Skin {index}: invalid or ambiguous bone {name}.")
            if joint is not None and (not valid_index(joint, nodes) or joint != child):
                raise ValueError(f"Skin {index}: existing joint conflicts with {name}.")
            recovered.append(child)
        if "skeleton" in skin and skin["skeleton"] != recovered[0]:
            raise ValueError(f"Skin {index}: existing skeleton conflicts with the limb root.")
        skin["joints"] = recovered
        repairs.append({"skin": index, "mesh": owner["name"], "joints": recovered})
    return repairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="New GLB path in an existing review directory")
    args = parser.parse_args()
    if any(path.suffix.lower() != ".glb" for path in (args.source, args.output)):
        parser.error("Choose .glb paths for the source and review output.")

    try:
        document, remaining_chunks = read_glb(args.source.read_bytes())
        repairs = recover_limbs(document)
        if not repairs:
            raise ValueError("No missing Factory limb joints found.")
        encoded = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        encoded += b" " * (-len(encoded) % 4)
        header = struct.pack("<4sIIII", b"glTF", 2, 20 + len(encoded) + len(remaining_chunks), len(encoded), JSON_CHUNK)
        with args.output.open("xb") as stream:
            stream.write(header + encoded + remaining_chunks)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f"Repair failed: {error}\n")
    print(json.dumps({"output": str(args.output), "repairs": repairs}))


if __name__ == "__main__":
    main()
