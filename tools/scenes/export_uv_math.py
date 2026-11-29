"""glTF has no math nodes: a picture whose Vector comes from a node chain (UV Map or Geometry Position -> Separate XYZ -> Math ->
Combine XYZ, e.g. the baked roads' Road_Asphalt: u = UVMeters.y / 7 + 0.5, v = UVMeters.x / 7) would be exported
on the plain UV map, and in the game the road markings repeat across the road (2026-11-29).

bake(objects): for every such material, evaluate the chain per face corner into a new UV layer of each mesh that
uses it and feed the picture straight from that layer. Export-time only (the scripts never save the .blend).
"""
import bpy

OPS = {
    "ADD": lambda a, b, c: a + b,
    "SUBTRACT": lambda a, b, c: a - b,
    "MULTIPLY": lambda a, b, c: a * b,
    "DIVIDE": lambda a, b, c: a / b if b else 0.0,
    "MULTIPLY_ADD": lambda a, b, c: a * b + c,
}


def _src(sock):
    return sock.links[0].from_socket if sock.links else None


def _value(sock, uv, cache):
    """Value of an input socket for one face corner; uv: {layer name: (u, v)}. Raises KeyError if unsupported."""
    s = _src(sock)
    if s is None:
        v = sock.default_value
        return tuple(v) if hasattr(v, "__len__") else float(v)
    n = s.node
    key = (n.name, s.identifier)
    if key in cache:
        return cache[key]
    if n.type == "UVMAP":
        u, v = uv[n.uv_map or ""]
        out = (u, v, 0.0)
    elif n.type == "NEW_GEOMETRY" and s.name == "Position":    # world position (the junctions' paving)
        out = uv["__pos__"]
    elif n.type == "SEPXYZ":
        vec = _value(n.inputs[0], uv, cache)
        out = vec["XYZ".index(s.name)]
    elif n.type == "COMBXYZ":
        out = tuple(float(_value(i, uv, cache)) for i in n.inputs[:3])
    elif n.type == "MATH" and n.operation in OPS:
        a, b, c = (float(_value(i, uv, cache)) for i in n.inputs[:3])
        out = OPS[n.operation](a, b, c)
    elif n.type == "VALUE":
        out = float(n.outputs[0].default_value)
    else:
        raise KeyError(n.type)
    cache[key] = out
    return out


def _chain_ok(sock):
    try:
        _value(sock, _Any(), {})
        return True
    except KeyError:
        return False


class _Any(dict):
    def __getitem__(self, k):
        return (0.0, 0.0, 0.0) if k == "__pos__" else (0.0, 0.0)


def bake(objects):
    """-> list of (material, uv layer) baked."""
    done = []
    for mat in {m for o in objects if o.type == "MESH" for m in o.data.materials if m and m.use_nodes}:
        nt = mat.node_tree
        imgs = [n for n in nt.nodes if n.type == "TEX_IMAGE" and n.inputs["Vector"].links
                and n.inputs["Vector"].links[0].from_node.type == "COMBXYZ" and _chain_ok(n.inputs["Vector"])]
        if not imgs:
            continue
        first = imgs[0].inputs["Vector"].links[0].from_node      # one chain per material (the pictures sharing it)
        imgs = [n for n in imgs if n.inputs["Vector"].links[0].from_node == first]
        layer = "UVBaked_" + mat.name[:40]
        for ob in [o for o in objects if o.type == "MESH" and mat.name in o.data.materials]:
            me, mw = ob.data, ob.matrix_world
            idx = [i for i, m in enumerate(me.materials) if m == mat]
            src = {lay.name: lay for lay in me.uv_layers}
            active = me.uv_layers.active.name if me.uv_layers.active else None
            new = me.uv_layers.get(layer) or me.uv_layers.new(name=layer)
            src = {k: me.uv_layers[k] for k in src}             # re-fetch: new() can move the layer data
            if active:
                me.uv_layers.active = me.uv_layers[active]
            for p in me.polygons:
                for li in p.loop_indices:
                    if p.material_index in idx:
                        uv = {k: tuple(lay.data[li].uv) for k, lay in src.items()}
                        uv[""] = uv.get(active, (0.0, 0.0))
                        uv["__pos__"] = tuple(mw @ me.vertices[me.loops[li].vertex_index].co)
                        vec = _value(imgs[0].inputs["Vector"], uv, {})
                        new.data[li].uv = (vec[0], vec[1])
                    else:
                        new.data[li].uv = me.uv_layers[active].data[li].uv if active else (0.0, 0.0)
        node = nt.nodes.new("ShaderNodeUVMap")
        node.uv_map = layer
        for img in imgs:
            nt.links.new(node.outputs["UV"], img.inputs["Vector"])
        done.append((mat.name, layer))
    return done
