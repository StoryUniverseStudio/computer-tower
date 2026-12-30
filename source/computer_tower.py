"""Builds the Computer tower node group: an upright desktop computer of about 2005. Imported by build.py."""
import bpy, math

def group(name):
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.is_modifier = True; I = g.interface
    I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    def S(p, n, t, d=None, lo=None, hi=None, sub=None, tip=''):
        s = I.new_socket(n, in_out='INPUT', socket_type='NodeSocket' + t, parent=p); s.description = tip
        if sub: s.subtype = sub
        if d is not None: s.default_value = d
        if lo is not None: s.min_value = lo
        if hi is not None: s.max_value = hi
        return s
    return g, I, S


class Nodes:
    """Short names for adding maths and geometry nodes."""
    def __init__(self, g): self.g, self.n, self.gi, self.made = g, 0, None, {}; self.gi = self.N('NodeGroupInput').outputs
    def N(self, t, **k):
        n = self.g.nodes.new(t); self.n += 1; n.name = f'{self.n}'; n.location = ((self.n % 40) * 190, -(self.n // 40) * 320)
        for a, b in k.items(): setattr(n, a, b)
        return n
    def L(self, a, b): self.g.links.new(a, b) if hasattr(a, "links") else self.put(a, b)   # plain numbers work too
    def put(self, v, s):
        if isinstance(v, (int, float, tuple)): s.default_value = int(v) if s.type == 'INT' else bool(v) if s.type == 'BOOLEAN' else v
        else: self.L(v, s)
    def m(self, op, *a):
        if all(isinstance(v, (int, float)) for v in a) and op in ('ADD', 'MULTIPLY', 'SUBTRACT', 'DIVIDE'): return {'ADD': lambda x, y: x + y, 'MULTIPLY': lambda x, y: x * y, 'SUBTRACT': lambda x, y: x - y, 'DIVIDE': lambda x, y: x / y}[op](*a)
        return self.once(('m', op, *a), lambda: self.fill(self.N('ShaderNodeMath', operation=op), a))
    def once(self, key, make):   # the same sum is only worked out once
        key = tuple(v.as_pointer() if hasattr(v, 'as_pointer') else v for v in key)
        if key not in self.made: self.made[key] = make()
        return self.made[key]
    def fill(self, n, a): [self.put(v, n.inputs[i]) for i, v in enumerate(a)]; return n.outputs[0]
    def add(self, *a): return a[0] if len(a) == 1 else self.m('ADD', a[0], self.add(*a[1:]))
    def mul(self, *a): return a[0] if len(a) == 1 else self.m('MULTIPLY', a[0], self.mul(*a[1:]))
    def sub(self, a, b): return self.m('SUBTRACT', a, b)
    def div(self, a, b): return self.m('DIVIDE', a, b)
    def mn(self, a, b): return self.m('MINIMUM', a, b)
    def mx(self, a, b): return self.m('MAXIMUM', a, b)
    def ab(self, a): return self.m('ABSOLUTE', a)
    def pw(self, a, b): return self.m('POWER', self.mx(a, 0.), b)
    def gt(self, a, b): return self.m('GREATER_THAN', a, b)
    def lt(self, a, b): return self.m('LESS_THAN', a, b)
    def cl(self, v, a=0., b=1.): return self.mn(self.mx(v, a), b)
    def sw(self, f, a, b): return self.add(self.mul(self.sub(1., f), a), self.mul(f, b))
    def ease(self, v, a, b):   # smooth 0 to 1 as v goes from a to b
        t = self.cl(self.div(self.sub(v, a), self.sub(b, a))); return self.mul(t, t, self.sub(3., self.mul(2., t)))
    def gauss(self, t): return self.m('EXPONENT', self.mul(t, t, -1.))
    def xyz(self, a, b, c):
        return self.once(('xyz', a, b, c), lambda: self.fill(self.N('ShaderNodeCombineXYZ'), (a, b, c)))
    def sep(self, v): return self.once(('sep', v), lambda: self.fill(self.N('ShaderNodeSeparateXYZ'), (v,)).node.outputs[:3])
    def rnd(self, i, a=0., b=1.):
        c = self.N('FunctionNodeInputInt'); c.integer = i; n = self.N('FunctionNodeRandomValue', data_type='FLOAT'); f = [s for s in n.inputs if s.type == 'VALUE']; f[0].default_value = a; f[1].default_value = b
        self.L(c.outputs[0], n.inputs['ID']); self.L(self.gi['Seed'], n.inputs['Seed']); return [o for o in n.outputs if o.type == 'VALUE'][0]
    def choose(self, sock, names):
        n = self.N('GeometryNodeMenuSwitch', data_type='INT'); n.enum_items.clear()
        for i, q in enumerate(names): n.enum_items.new(q); n.inputs[q].default_value = i
        self.L(self.gi[sock], n.inputs[0]); return n.outputs[0]
    def pick(self, idx, *v):
        n = self.N('GeometryNodeIndexSwitch', data_type='FLOAT'); [n.index_switch_items.new() for _ in v[2:]]; self.L(idx, n.inputs[0]); [self.put(q, n.inputs[i + 1]) for i, q in enumerate(v)]; return n.outputs[0]
    def noise(self, p, f, det=2., o=0.):   # about -1 to 1
        off = [self.rnd(q, 0., 60.) for q in (1, 2, 3)]; n = self.N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.; n.inputs['Detail'].default_value = det
        f = f if isinstance(f, tuple) else (f,) * 3; self.L(self.xyz(*(self.add(self.mul(v, f[q]), off[q], o * (q + 1)) for q, v in enumerate(p))), n.inputs['Vector']); return self.mul(self.sub(n.outputs[0], .5), 2.4)
    def cells(self, p, size, smooth=.2):   # distance to the middle of each dent
        v = self.N('ShaderNodeTexVoronoi', voronoi_dimensions='3D', feature='SMOOTH_F1'); v.inputs['Scale'].default_value = 1.; v.inputs['Randomness'].default_value = .9; v.inputs['Smoothness'].default_value = smooth
        size = size if isinstance(size, tuple) else (size,) * 3; self.L(self.xyz(*(self.add(self.div(q, size[w]), self.rnd(w + 5, 0., 60.)) for w, q in enumerate(p))), v.inputs['Vector']); return v.outputs['Distance']
    def keep(self, geo, vals, domain='POINT'):   # stores values so that later nodes see the originals
        c = self.N('GeometryNodeCaptureAttribute', domain=domain); [c.capture_items.new('FLOAT', q) for q in vals]; self.L(geo, c.inputs[0]); [self.put(v, c.inputs[q]) for q, v in vals.items()]; return c.outputs[0], c.outputs
    def move(self, geo, pos): n = self.N('GeometryNodeSetPosition'); self.L(geo, n.inputs['Geometry']); self.L(pos, n.inputs['Position']); return n.outputs[0]
    def store(self, geo, name, v, t='FLOAT', domain='POINT'):
        q = self.N('GeometryNodeStoreNamedAttribute', data_type=t, domain=domain); q.inputs['Name'].default_value = name; self.L(geo, q.inputs['Geometry']); self.L(v, next(s for s in q.inputs if s.name == 'Value' and s.enabled)); return q.outputs[0]
    def named(self, name): n = self.N('GeometryNodeInputNamedAttribute', data_type='FLOAT'); n.inputs['Name'].default_value = name; return n.outputs['Attribute']
    def on_face(self, v): n = self.N('GeometryNodeFieldOnDomain', data_type='FLOAT', domain='FACE'); self.L(v, n.inputs[0]); return n.outputs[0]
    def paint(self, geo, mat, where=None):
        n = self.N('GeometryNodeSetMaterial'); self.L(geo, n.inputs['Geometry']); self.L(self.gi[mat], n.inputs['Material'])
        if where is not None: self.L(where, n.inputs['Selection'])
        return n.outputs[0]
    def finish(self, geo, smooth, angle):
        n = self.N('GeometryNodeSetShadeSmooth'); self.L(geo, n.inputs[0]); self.L(smooth, n.inputs['Shade Smooth'] if 'Shade Smooth' in n.inputs else n.inputs[2]); geo = n.outputs[0]
        n = self.N('GeometryNodeSetShadeSmooth', domain='EDGE'); self.L(geo, n.inputs[0]); self.L(self.lt(self.N('GeometryNodeInputMeshEdgeAngle').outputs[0], angle), n.inputs['Shade Smooth'] if 'Shade Smooth' in n.inputs else n.inputs[2]); self.L(n.outputs[0], self.N('NodeGroupOutput').inputs[0])
    def curve(self, v, vals):   # a smooth line through evenly spaced values, as v goes from 0 to 1
        return self.once(('curve', v, *vals), lambda: self.curve_(v, vals))
    def curve_(self, v, vals):
        n = self.N('ShaderNodeFloatCurve'); c = n.mapping; c.use_clip = False; p = c.curves[0].points; k = len(vals) - 1
        p[0].location = (0., vals[0]); p[1].location = (1., vals[-1])
        for i in range(1, k): p.new(i / k, vals[i])
        for q in p: q.handle_type = 'AUTO'
        c.update(); self.L(self.cl(v), n.inputs['Value']); return n.outputs[0]
    def vm(self, op, a, b=None, scale=None):
        n = self.N('ShaderNodeVectorMath', operation=op); self.put(a, n.inputs[0]); self.put(b, n.inputs[1]) if b is not None else None; self.put(scale, n.inputs['Scale']) if scale is not None else None
        return n.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else n.outputs[0]
    def hold(self, geo, **vals):   # like keep, for vectors
        c = self.N('GeometryNodeCaptureAttribute'); [c.capture_items.new('VECTOR', k) for k in vals]; self.L(geo, c.inputs[0]); [self.put(v, c.inputs[k]) for k, v in vals.items()]; return c.outputs[0], c.outputs
    def index(self): return self.once(('GeometryNodeInputIndex',), lambda: self.N('GeometryNodeInputIndex').outputs[0])
    def here(self): return self.once(('GeometryNodeInputPosition',), lambda: self.N('GeometryNodeInputPosition').outputs[0])
    def normal(self): return self.once(('GeometryNodeInputNormal',), lambda: self.N('GeometryNodeInputNormal').outputs[0])
    def flip(self, geo): n = self.N('GeometryNodeFlipFaces'); self.L(geo, n.inputs[0]); return n.outputs[0]
    def on_surface(self, geo, uv, value, at):   # the value of a surface at a place on its map
        n = self.N('GeometryNodeSampleUVSurface', data_type='FLOAT_VECTOR'); self.L(geo, n.inputs['Mesh']); self.L(value, n.inputs['Value']); self.L(uv, n.inputs['UV Map'] if 'UV Map' in n.inputs else n.inputs['Source UV Map']); self.L(at, n.inputs['Sample UV']); return n.outputs[0]



def new(name, g, col, **k):
    o = bpy.data.objects.new(name, bpy.data.meshes.new(name)); col.objects.link(o); md = o.modifiers.new(g.name, 'NODES'); md.node_group = g; setin(md, **k); return o


def setin(md, **k):
    ids = {s.name: s.identifier for s in md.node_group.interface.items_tree if s.item_type == 'SOCKET' and s.in_out == 'INPUT'}
    for n, v in k.items(): getattr(md.properties.inputs, ids[n.replace('_', ' ')]).value = v


def swap(q, f, a, b):
    n = q.N('GeometryNodeSwitch', input_type='GEOMETRY'); q.L(f, n.inputs[0]); q.L(a, n.inputs[1]) if a else None; q.L(b, n.inputs[2]) if b else None; return n.outputs[0]


def join(q, *geo):
    j = q.N('GeometryNodeJoinGeometry'); [q.L(a, j.inputs[0]) for a in geo[::-1]]; return j.outputs[0]


def slab(q, L, W, T, r, steps, ends=0., least=(1., 1., 1.), ring=(3., 1., 0.)):
    """A box with rounded edges. Its points are worked out flat, so the caller can bend it. `ends` leaves that much of the X ends sharp, as 0 or 1."""
    add, mul, sub, div = q.add, q.mul, q.sub, q.div; lvl = q.lvl; ke = q.pick(lvl, *ring); ke1 = q.mx(ke, 1.); half = [mul(v, .5) for v in (L, W, T)]; r = mul(q.mn(r, mul(q.mn(q.mn(L, W), T), .45)), q.mn(ke, 1.)); n = [q.mx(q.m('ROUND', div(v, s)), k) for v, s, k in zip((L, W, T), steps, least)]
    c = q.N('GeometryNodeMeshCube'); c.inputs['Size'].default_value = (2., 2., 2.); [q.L(add(a, mul(ke, 2.), 1.), c.inputs[f'Vertices {b}']) for a, b in zip(n, 'XYZ')]; f = q.N('GeometryNodeCaptureAttribute', domain='FACE'); f.capture_items.new('VECTOR', 'side'); q.L(c.outputs[0], f.inputs[0]); q.L(q.normal(), f.inputs['side']); at = []
    for u, k, h_ in zip(q.sep(q.here()), n, half): i = q.m('ROUND', mul(add(u, 1.), .5, add(k, mul(ke, 2.)))); at.append(add(mul(h_, -1.), mul(div(q.mn(i, ke), ke1), r), mul(div(q.cl(sub(i, ke), 0., k), k), sub(mul(h_, 2.), mul(q.mn(ke, 1.), r, 2.))), mul(div(q.mx(sub(sub(i, ke), k), 0.), ke1), r)))
    geo, C = q.keep(f.outputs[0], dict(x=at[0], y=at[1], z=at[2])); inner = [q.cl(C[a], sub(r, h_), sub(h_, r)) for a, h_ in zip('xyz', half)]; d = [sub(C[a], b) for a, b in zip('xyz', inner)]; d[0] = mul(d[0], sub(1., ends)) if ends else d[0]; long = q.mx(q.m('SQRT', add(mul(d[0], d[0]), mul(d[1], d[1]), mul(d[2], d[2]))), 1e-9); d = [mul(v, q.gt(r, 1e-9)) for v in d]
    pos = [add(b, mul(div(e, long), r)) for b, e in zip(inner, d)]; pos[0] = C['x'] if ends else pos[0]; gaps = [sub(h_, q.ab(C[a])) for a, h_ in zip('xyz', half)]; lo, hi = q.mn(q.mn(*gaps[:2]), gaps[2]), q.mx(q.mx(*gaps[:2]), gaps[2]); edge = sub(sub(add(*gaps), lo), hi) if not ends else q.mx(gaps[1], gaps[2])   # how far each point is from the nearest edge
    return geo, dict(x=C['x'], y=C['y'], z=C['z'], pos=pos, edge=edge, side=q.sep(f.outputs['side']))


def path(q, s, v, parts, start=0., stop=0.):
    """Bends a flat strip. `parts` is a list of (length, turn before it). s runs along it and v across it. `start` and `stop` are the angles of the end cuts."""
    add, mul, sub, div = q.add, q.mul, q.sub, q.div; cos, sin, tan = (lambda a: q.m('COSINE', a)), (lambda a: q.m('SINE', a)), (lambda a: q.m('TANGENT', a)); px = py = 0.; way = 0.; nodes = [(0., 0.)]; dirs = []; used = [1.]
    for i, (l, turn) in enumerate(parts): way = add(way, turn) if i else 0.; dirs.append((cos(way), sin(way)) if i else (1., 0.)); px, py = add(px, mul(l, dirs[-1][0])), add(py, mul(l, dirs[-1][1])); nodes.append((px, py))
    used = [1.] + [q.gt(l, 1e-6) for l, _ in parts[1:]] + [0.]; M = [(tan(start), 1.)]
    for i in range(1, len(parts) + 1):
        d0 = dirs[i - 1]; end = (add(mul(d0[1], -1.), mul(d0[0], tan(stop))), add(d0[0], mul(d0[1], tan(stop))))
        if i == len(parts): M.append(end); continue
        d1 = dirs[i]; k = div(1., add(1., mul(d0[0], d1[0]), mul(d0[1], d1[1]))); M.append(tuple(q.sw(used[i], end[a], mul(add(*n), k)) for a, n in enumerate((((mul(d0[1], -1.)), mul(d1[1], -1.)), (d0[0], d1[0])))))
    x, y = mul(v, M[0][0]), mul(v, M[0][1]); before = 0.
    for i, (l, _) in enumerate(parts):
        t = mul(q.cl(div(sub(s, before), q.mx(l, 1e-6)), 0., 1.), used[i]); before = add(before, l); x = add(x, mul(t, add(sub(nodes[i + 1][0], nodes[i][0]), mul(v, sub(M[i + 1][0], M[i][0]))))); y = add(y, mul(t, add(sub(nodes[i + 1][1], nodes[i][1]), mul(v, sub(M[i + 1][1], M[i][1])))))
    return x, y


def lathe(q, shape, r, cols):   # a small turned piece on the Z axis. `shape` is a list of (radius, height), from the middle of the top round to the middle of the bottom
    rows = len(shape) - 1; gr = q.N('GeometryNodeMeshGrid'); gr.inputs[0].default_value = gr.inputs[1].default_value = 1.; gr.inputs[2].default_value = rows + 1; q.L(q.add(cols, 1.), gr.inputs[3]); a, b, _ = q.sep(q.here()); i, j = q.m('ROUND', q.mul(q.add(a, .5), rows)), q.m('ROUND', q.mul(q.add(b, .5), cols)); w = q.mul(q.div(q.m('MODULO', j, cols), cols), 2 * math.pi); rr, h = q.mul(q.pick(i, *[c[0] for c in shape]), r), q.pick(i, *[c[1] for c in shape])
    m = q.move(gr.outputs[0], q.xyz(q.mul(rr, q.m('COSINE', w)), q.mul(rr, q.m('SINE', w)), h)); X, Y, Z = q.sep(q.here()); m = q.store(m, 'UVMap', q.xyz(q.add(X, Z), Y, 0.), 'FLOAT2', 'CORNER'); md = q.N('GeometryNodeMergeByDistance'); md.inputs['Distance'].default_value = 1e-7; q.L(m, md.inputs[0]); return md.outputs[0]


def place(q, points, piece, turn=None):
    n = q.N('GeometryNodeInstanceOnPoints'); q.L(points, n.inputs['Points']); q.L(piece, n.inputs['Instance'])
    if turn is not None: e = q.N('FunctionNodeEulerToRotation'); q.L(turn, e.inputs[0]); q.L(e.outputs[0], n.inputs['Rotation'])
    r = q.N('GeometryNodeRealizeInstances'); q.L(n.outputs[0], r.inputs[0]); return r.outputs[0]


def levels(q, menu): q.lvl = q.choose('Detail', ('Hero', 'Standard', 'Background')); menu.default_value = 'Hero'; return (lambda *v: q.pick(q.lvl, *v)), q.pick(q.lvl, 1., 1., 0.)
DETAIL = 'Hero for close-ups, Standard for a few metres away, Background for filling a scene'


def tube(q, curve, r, sides, caps=True):   # a round wire along a curve
    c = q.N('GeometryNodeCurvePrimitiveCircle'); c.inputs['Radius'].default_value = 1.; q.L(sides, c.inputs['Resolution']); n = q.N('GeometryNodeSetCurveNormal'); n.inputs['Mode'].default_value = 'Minimum Twist'; q.L(curve, n.inputs[0]); far = q.N('GeometryNodeSplineParameter').outputs['Length']; path, A = q.keep(n.outputs[0], dict(s=far)); prof, P = q.keep(c.outputs[0], dict(v=q.N('GeometryNodeSplineParameter').outputs['Factor']))
    m = q.N('GeometryNodeCurveToMesh'); q.L(path, m.inputs['Curve']); q.L(prof, m.inputs['Profile Curve']); q.put(r, m.inputs['Scale']); m.inputs['Fill Caps'].default_value = caps; v = q.ab(q.sub(P['v'], .5)); return q.store(m.outputs[0], 'UVMap', q.xyz(A['s'], q.mul(v, r, 6.2832), 0.), 'FLOAT2', 'CORNER')


def points(q, count, x, y, z, make):   # a line through `count` places. `make` turns the number of each place into a position
    n = q.N('GeometryNodeMeshLine'); n.inputs['Offset'].default_value = (.001, 0., 0.); q.L(count, n.inputs['Count']) if hasattr(count, 'links') else n.inputs['Count'].__setattr__('default_value', int(count)); c = q.N('GeometryNodeMeshToCurve'); q.L(q.move(n.outputs[0], q.xyz(*make(q.index()))), c.inputs[0]); return c.outputs[0]


def rubbed(q, geo, amount):   # how worn each point is, for materials that show it
    X, Y, Z = q.sep(q.here()); return q.store(geo, 'wear', q.cl(q.mul(q.ease(q.noise((X, Y, Z), 45., 3.), .15, .9), amount)))


def smooth(q, pts, steps):   # a smooth curve through a short list of places
    c = points(q, len(pts), 0, 0, 0, lambda i: [q.pick(i, *[p[a] for p in pts]) for a in range(3)]); t = q.N('GeometryNodeCurveSplineType', spline_type='CATMULL_ROM'); q.L(c, t.inputs[0]); r = q.N('GeometryNodeSetSplineResolution'); q.L(t.outputs[0], r.inputs[0]); r.inputs['Resolution'].default_value = 16; s = q.N('GeometryNodeResampleCurve'); q.L(r.outputs[0], s.inputs[0]); q.L(steps, s.inputs['Count']); return s.outputs[0]


def boole(q, base, cuts, op='DIFFERENCE'):
    n = q.N('GeometryNodeMeshBoolean', operation=op, solver='EXACT')
    if op == 'DIFFERENCE': q.L(base, n.inputs['Mesh 1'])
    [q.L(c, n.inputs['Mesh 2']) for c in cuts]; return n.outputs[0]


def exact(q, geo, on):
    """Puts back the true direction of every rounded surface after cutting, so big flat faces stay flat. Boxes remember it in `aim`, and cut faces point the other way."""
    n = q.N('GeometryNodeInputNamedAttribute', data_type='FLOAT_VECTOR'); n.inputs['Name'].default_value = 'aim'; aim = n.outputs['Attribute']; f = q.N('GeometryNodeFieldOnDomain', data_type='FLOAT_VECTOR', domain='FACE'); q.L(q.N('GeometryNodeInputNormal').outputs['True Normal'], f.inputs[0]); face = f.outputs[0]; long = q.vm('LENGTH', aim); side = q.sub(q.mul(q.gt(q.vm('DOT_PRODUCT', aim, face), 0.), 2.), 1.); usual = q.N('GeometryNodeInputNormal').outputs['Normal']; m = q.N('ShaderNodeMix', data_type='VECTOR'); good = q.mul(q.gt(long, .5), q.gt(q.ab(q.vm('DOT_PRODUCT', aim, face)), .55)); q.L(good, m.inputs[0]); vs = [s for s in m.inputs if s.type == 'VECTOR' and s.enabled]; q.L(usual, vs[-2]); q.L(q.vm('SCALE', aim, scale=side), vs[-1]); want = next(o for o in m.outputs if o.type == 'VECTOR' and o.enabled)
    s = q.N('GeometryNodeSetMeshNormal', mode='FREE', domain='CORNER'); q.L(geo, s.inputs[0]); q.L(want, next(x for x in s.inputs if x.type == 'VECTOR')); drop = q.N('GeometryNodeRemoveAttribute'); q.L(swap(q, on, geo, s.outputs[0]), drop.inputs[0]); drop.inputs['Name'].default_value = 'aim'; return drop.outputs[0]


def boxes():   # the rounded box that everything here is made from
    g, I, S = group('Rounded box'); g.is_modifier = False; [S(None, n, 'Float', 0.) for n in ('X from', 'X to', 'Y from', 'Y to', 'Z from', 'Z to', 'Radius')]; S(None, 'Number', 'Int', 1); S(None, 'Edge wear', 'Float', .3); S(None, 'Seed', 'Int', 1); S(None, 'Level', 'Int', 0)
    q = Nodes(g); gi = q.gi; add, mul, sub, div, sw = q.add, q.mul, q.sub, q.div, q.sw; q.lvl = gi['Level']; r = gi['Radius']; sides = [(gi[a + ' from'], gi[a + ' to']) for a in 'XYZ']; size = [sub(b, a) for a, b in sides]; mids = [mul(add(a, b), .5) for a, b in sides]
    geo, C = slab(q, *size, r, (9., 9., 9.), ring=(6., 3., 0.)); rr = q.mn(r, mul(q.mn(q.mn(size[0], size[1]), size[2]), .45)); inn = [q.cl(C[a], sub(rr, mul(l, .5)), sub(mul(l, .5), rr)) for a, l in zip('xyz', size)]; aim = q.vm('NORMALIZE', q.xyz(*[sub(p, b) for p, b in zip(C['pos'], inn)])); sx, sy, sz = [q.gt(q.ab(v), .5) for v in C['side']]; P = [add(p, m) for p, m in zip(C['pos'], mids)]; num = mul(gi['Number'], 1.)
    w = mul(q.gauss(div(C['edge'], .0015)), q.cl(add(.35, q.noise((add(P[0], num), P[1], P[2]), 60., 3.))), gi['Edge wear']); geo, K = q.keep(geo, dict(x=P[0], y=P[1], z=P[2], w=w)); geo, V = q.hold(geo, aim=aim); geo = q.move(geo, q.xyz(K['x'], K['y'], K['z'])); shift = [q.m('FRACT', mul(num, k)) for k in (.618, .387)]; geo = q.store(geo, 'UVMap', q.xyz(add(sw(sz, K['z'], K['y']), shift[0]), add(sw(sz, sw(sy, K['y'], K['x']), K['x']), shift[1]), 0.), 'FLOAT2', 'CORNER'); geo = q.store(q.store(geo, 'aim', V['aim'], 'FLOAT_VECTOR', 'CORNER'), 'wear', K['w']); q.L(geo, q.N('NodeGroupOutput').inputs[0]); return g


def boxer(q):   # box((x0, x1), (y0, y1), (z0, z1), radius, material) makes a rounded box
    inner = boxes(); ids = iter(range(100, 9000, 3))
    def box(x, y, z, r, mat=None):
        n = q.N('GeometryNodeGroup', node_tree=inner); vals = dict(zip(('X from', 'X to', 'Y from', 'Y to', 'Z from', 'Z to'), (*x, *y, *z))); vals.update({'Radius': r, 'Number': next(ids), 'Edge wear': q.gi['Edge wear'], 'Seed': q.gi['Seed'], 'Level': q.lvl}); [q.put(v, n.inputs[k]) for k, v in vals.items()]; return q.paint(n.outputs[0], mat) if mat else n.outputs[0]
    return box


def spin(q, geo, axis, angle, pivot=(0., 0., 0.), shift=(0., 0., 0.)):   # turns a piece round a point, with the directions of its faces
    def turned(v, about): n = q.N('ShaderNodeVectorRotate', rotation_type='AXIS_ANGLE'); q.put(v, n.inputs['Vector']); q.put(about, n.inputs['Center']); n.inputs['Axis'].default_value = axis; q.put(angle, n.inputs['Angle']); return n.outputs[0]
    c = q.xyz(*pivot); n = q.N('GeometryNodeInputNamedAttribute', data_type='FLOAT_VECTOR'); n.inputs['Name'].default_value = 'aim'; geo = q.store(geo, 'aim', turned(n.outputs['Attribute'], (0., 0., 0.)), 'FLOAT_VECTOR', 'CORNER'); return q.move(geo, q.vm('ADD', turned(q.here(), c), q.xyz(*shift)))


def shift(q, geo, x, y, z): return q.move(geo, q.vm('ADD', q.here(), q.xyz(x, y, z)))


def lie(q, geo, up):   # lays a piece that stands on Z down along X
    X, Y, Z = q.sep(q.here()); return q.move(geo, q.xyz(Z, Y, q.sub(up, X)))


def end(q, geo, angle=.62):   # smooth where the surface curves, sharp at real corners
    s = q.N('GeometryNodeSetShadeSmooth', domain='EDGE'); q.L(geo, s.inputs[0]); e = q.N('GeometryNodeInputMeshEdgeAngle'); q.L(q.lt(e.outputs[0], angle), next(x for x in s.inputs if x.name == 'Shade Smooth')); f = q.N('GeometryNodeSetShadeSmooth', domain='FACE'); q.L(s.outputs[0], f.inputs[0]); next(x for x in f.inputs if x.name == 'Shade Smooth').default_value = True; q.L(exact(q, f.outputs[0], 1.), q.N('NodeGroupOutput').inputs[0])


def common(I, S, mats, wear=.3):
    S(None, 'Seed', 'Int', 1, 0, 100000); S(None, 'Edge wear', 'Float', wear, 0., 1., 'FACTOR'); [S(None, m, 'Material') for m in mats]; return S(None, 'Detail', 'Menu', tip=DETAIL)


def ready(g, menu): q = Nodes(g); return (q, q.gi, q.add, q.mul, q.sub, q.div, q.sw, *levels(q, menu))


def edge(z0, z1, low, high, n=5):   # the outline of a rounded plate, as (how far in from the side, height). `low` and `high` are the roundness of its bottom and top
    out = []
    for k in range(n + 1): a = math.pi / 2 * k / n; out.append((high * (1 - math.sin(a)), (z1, high * (1 - math.cos(a)), -1)))
    for k in range(n + 1): a = math.pi / 2 * k / n; out.append((low * (1 - math.cos(a)), (z0, low * (1 - math.sin(a)), 1)))
    return out


def plate(q, x, y, z, corner, low, high, mat, sides):   # a plate with rounded corners seen from above, and rounded top and bottom edges
    add, mul, sub = q.add, q.mul, q.sub; rows = [(inset, add(a, h * s)) for inset, (a, h, s) in edge(z[0], z[1], low, high)]; shape = [(0., rows[0][1])] + [(sub(1., q.div(i, corner)), h) for i, h in rows] + [(0., rows[-1][1])]
    m = lathe(q, shape, 1., sides); X, Y, Z = q.sep(q.here()); way = lambda v: mul(q.m('SIGN', v), q.gt(q.ab(v), 1e-4)); mid = lambda s: mul(add(*s), .5); half = lambda s: mul(sub(s[1], s[0]), .5)
    m = q.move(m, q.xyz(add(mid(x), mul(way(X), sub(half(x), corner)), mul(X, corner)), add(mid(y), mul(way(Y), sub(half(y), corner)), mul(Y, corner)), Z)); X, Y, Z = q.sep(q.here()); return q.paint(q.store(m, 'UVMap', q.xyz(add(X, Z), add(Y, Z), 0.), 'FLOAT2', 'CORNER'), mat)


def along(q, geo, axis, x=0., y=0., z=0.):   # turns a piece that stands on Z to point along X or Y, and puts it in place
    X, Y, Z = q.sep(q.here()); a = q.add; return q.move(geo, q.xyz(a(Z, x), a(Y, y), q.sub(z, X)) if axis == 'x' else q.xyz(a(X, x), a(Z, y), q.sub(z, Y)))


def loft(q, rows, mat, sides):   # a rounded box whose outline changes from the front to the back. Each row is (half width, bottom, top, corner radius, Y)
    add, mul, sub = q.add, q.mul, q.sub; n = len(rows); m = lathe(q, [(0., 0.)] + [(1., -float(k)) for k in range(n)] + [(0., -float(n - 1))], 1., sides); X, Y, Z = q.sep(q.here()); i = q.m('ROUND', mul(Z, -1.)); hw, lo, hi, c, y = [q.pick(i, *[r[a] for r in rows]) for a in range(5)]; way = lambda v: mul(q.m('SIGN', v), q.gt(q.ab(v), 1e-4))
    m = q.move(m, q.xyz(add(mul(way(X), sub(hw, c)), mul(X, c)), y, add(mul(add(lo, hi), .5), mul(way(Y), sub(mul(sub(hi, lo), .5), c)), mul(Y, c)))); X, Y, Z = q.sep(q.here()); return q.paint(q.store(m, 'UVMap', q.xyz(add(X, mul(Z, .5)), add(Y, Z), 0.), 'FLOAT2', 'CORNER'), mat)


def end_on(q, geo, curve, last):   # puts a piece that stands on Z on the end of a curve, pointing away from it
    sc = q.N('GeometryNodeSampleCurve', mode='FACTOR'); q.L(curve, sc.inputs['Curves']); sc.inputs['Factor'].default_value = float(last); out = sc.outputs['Tangent'] if last else q.vm('SCALE', sc.outputs['Tangent'], scale=-1.); steep = q.gt(q.ab(q.sep(out)[2]), .8); ax = q.N('FunctionNodeAxesToRotation', primary_axis='Z', secondary_axis='Y'); q.L(out, ax.inputs[0]); q.L(q.xyz(0., steep, q.sub(1., steep)), ax.inputs[1]); t = q.N('GeometryNodeTransform'); q.L(geo, t.inputs[0]); q.L(sc.outputs['Position'], t.inputs['Translation']); q.L(ax.outputs[0], t.inputs['Rotation']); return t.outputs[0]


def build():
    g, I, S = group('Computer tower'); d = 'DISTANCE'
    S(None, 'Width', 'Float', .185, .165, .24, d); S(None, 'Height', 'Float', .420, .36, .56, d); S(None, 'Depth', 'Float', .430, .36, .56, d); S(None, 'Disc drives', 'Int', 2, 0, 3); S(None, 'Floppy drive', 'Bool', True)
    menu = common(I, S, ('Case', 'Front', 'Trim', 'Buttons', 'Metal', 'Light'))
    q, gi, add, mul, sub, div, sw, fine, mid = ready(g, menu); box = boxer(q); pi = math.pi
    W, H, D = gi['Width'], gi['Height'], gi['Depth']; hw, y0, y1 = mul(W, .5), mul(D, -.5), mul(D, .5); lo = .012; sides = fine(80., 36., 16.); f = add(y0, .032); row = lambda i, y, c: (sub(hw, i), add(lo, i), sub(H, i), c, add(y0, y)); fascia = loft(q, [row(.0100, 0., .008), row(.0055, .0012, .010), row(.0022, .0040, .012), row(.0005, .0085, .013), row(0., .014, .013), row(0., .0325, .013)], 'Front', sides)
    body = box((sub(.0016, hw), sub(hw, .0016)), (add(f, .0005), sub(y1, .001)), (add(lo, .001), sub(H, .001)), .0010, 'Metal'); panels = [box(x, (add(f, .0012), sub(y1, .012)), (add(lo, .004), sub(H, .0045)), .0008, 'Case') for x in ((mul(hw, -1.), sub(.004, hw)), (sub(hw, .004), hw))] + [box((sub(.0005, hw), sub(hw, .0005)), (add(f, .0012), sub(y1, .003)), (sub(H, .004), H), .0010, 'Case')]; feet = [box((sub(mul(hw, a * .72), .011), add(mul(hw, a * .72), .011)), (sub(mul(D, b * .38), .014), add(mul(D, b * .38), .014)), (0., add(lo, .003)), .002, 'Trim') for a in (-1, 1) for b in (-1, 1)]
    bay = lambda k: sub(H, .038 + .0445 * k); wide = .0735; parts = []
    for k in range(3):   # drives, or a plain cover where there is none
        z = bay(k); on = q.gt(gi['Disc drives'], k + .5); tray = join(q, box((-wide, wide), (sub(y0, .0008), add(y0, .010)), (sub(z, .0205), add(z, .0205)), .0010, 'Trim'), box((-.0650, .0650), (sub(y0, .0018), add(y0, .008)), (add(z, .0010), add(z, .0155)), .0010, 'Trim'), box((.0440, .0600), (sub(y0, .0022), add(y0, .008)), (sub(z, .0140), sub(z, .0080)), .0008, 'Buttons'), box((-.0600, -.0540), (sub(y0, .0012), add(y0, .008)), (sub(z, .0120), sub(z, .0100)), .0003, 'Light')); blank = box((-wide, wide), (sub(y0, .0004), add(y0, .010)), (sub(z, .0205), add(z, .0205)), .0012, 'Front'); parts.append(swap(q, on, blank, tray))
    z = sub(bay(3), -.0060); flop = join(q, box((-.0510, .0510), (sub(y0, .0008), add(y0, .010)), (sub(z, .0125), add(z, .0125)), .0008, 'Trim'), box((-.0460, .0460), (sub(y0, .0012), add(y0, .008)), (add(z, .0015), add(z, .0050)), .0002, 'Case'), box((.0300, .0420), (sub(y0, .0026), add(y0, .008)), (sub(z, .0085), sub(z, .0040)), .0006, 'Buttons')); parts.append(swap(q, gi['Floppy drive'], None, flop))
    facing = lambda shape, r, x, z, m: q.paint(shift(q, spin(q, along(q, lathe(q, shape, r, fine(56., 28., 10.)), 'y', -x, 0., z), (0., 0., 1.), pi), 0., y0, 0.), m); zb = add(lo, mul(sub(H, lo), .43)); parts += [facing([(0., .0004), (.96, .0004), (1., 0.), (1., -.008), (0., -.008)], .0165, 0., zb, 'Trim'), facing([(0., .0018), (.70, .0022), (.92, .0019), (1., .0010), (1., -.006), (0., -.006)], .0140, 0., zb, 'Buttons'), facing([(0., .0012), (.8, .0012), (1., .0004), (1., -.006), (0., -.006)], .0040, 0., sub(zb, .030), 'Buttons'), facing([(0., .0005), (.7, .0004), (1., 0.), (1., -.006), (0., -.006)], .0018, .028, zb, 'Light'), facing([(0., .0005), (.7, .0004), (1., 0.), (1., -.006), (0., -.006)], .0018, .036, zb, 'Light')]
    zp = add(lo, .045); parts += [box((-.0400, .0400), (sub(y0, .0003), add(y0, .008)), (sub(zp, .0100), add(zp, .0100)), .0010, 'Trim')] + [box((x - .0065, x + .0065), (sub(y0, .0007), add(y0, .008)), (sub(zp, .0028), add(zp, .0028)), .0003, 'Metal') for x in (-.026, -.008)] + [facing([(0., .0005), (.62, .0005), (.66, .0010), (1., .0008), (1., -.006), (0., -.006)], .0040, x, zp, 'Metal') for x in (.012, .026)]; parts += [box((-.055, .055), (sub(y0, .0003), add(y0, .008)), (add(lo, .075 + .009 * k), add(lo, .0785 + .009 * k)), .0004, 'Trim') for k in range(5)]
    # the back: a power supply with its socket and fan, the sockets of the main board and the card slots
    yb = sub(y1, .001); rear = lambda x0, x1, za, zb_, out, m, r=.0004: box((x0, x1), (sub(yb, .006), add(yb, out)), (za, zb_), r, m); zs = sub(H, .046); inlet = boole(q, box((-.066, -.038), (sub(yb, .010), add(yb, .0016)), (sub(zs, .0115), add(zs, .0115)), .0010, 'Trim'), [box((-.0635, -.0405), (sub(yb, .006), add(yb, .01)), (sub(zs, .0085), add(zs, .0085)), .0010, 'Trim')]); round_ = lambda shape, r, x, z, m: q.paint(along(q, lathe(q, shape, r, sides), 'y', x, yb, z), m)
    parts += [inlet] + [q.paint(along(q, lathe(q, [(0., .0005), (1., .0005), (1., -.0075), (0., -.0075)], .0011, fine(16., 10., 6.)), 'y', x, yb, add(zs, dz)), 'Metal') for x, dz in ((-.059, -.002), (-.045, -.002), (-.052, .003))]; parts += [round_([(0., .0003), (1., .0003), (1., -.004), (0., -.004)], .034, .032, zs, 'Trim')] + [round_([(r_ - .035, .0012), (r_ + .035, .0012), (r_ + .035, -.001), (r_ - .035, -.001), (r_ - .035, .0012)], .034, .032, zs, 'Metal') for r_ in (.30, .55, .80)]
    zi = sub(H, .160); parts += [rear(-.085, -.045, sub(zi, .062), add(zi, .062), .0003, 'Trim')] + [rear(-.078, -.065, add(zi, .010 + .008 * k), add(zi, .0155 + .008 * k), .0008, 'Metal') for k in range(4)] + [rear(-.080, -.049, sub(zi, .038), sub(zi, .023), .0020, 'Buttons', .002)] + [round_([(0., .0004), (.60, .0004), (.64, .0012), (1., .0010), (1., -.003), (0., -.003)], .0045, -.053, add(zi, dz), 'Metal') for dz in (.016, .029, .042)]; parts += [rear(-.066, .040, add(lo, .022 + .0203 * k), add(lo, .038 + .0203 * k), .0006, 'Metal', .0006) for k in range(5)]
    geo = rubbed(q, join(q, fascia, body, *panels, *feet, *parts), gi['Edge wear'])
    end(q, geo); return g
