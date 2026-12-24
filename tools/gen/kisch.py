"""Tiny KiCad 10 schematic writer: symbols from libraries, wires, labels,
power symbols, junctions, no-connects, text. Tracks intended connectivity so
the result can be checked against kicad-cli's netlist."""
import math, uuid as _uuid, sys, os
sys.path.insert(0, os.path.dirname(__file__) + '/..')
from sexp import parse, find, first, unq

NS = _uuid.UUID('6b1d9d6e-1d0a-4c8e-9a51-6a3b0c2f7e11')
def uid(*k): return str(_uuid.uuid5(NS, '/'.join(map(str, k))))

def q(s): return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
def num(v):
    v = round(v, 4)
    return ('%.4f' % v).rstrip('0').rstrip('.') if v != int(v) else str(int(v))

def dump(node, ind=0):
    """Serialise a parsed s-expression back to text (KiCad style)."""
    if not isinstance(node, list): return node
    simple = all(not isinstance(c, list) for c in node)
    if simple: return '(' + ' '.join(node) + ')'
    out = '(' + ' '.join(c for c in node if not isinstance(c, list) and node.index(c) == 0) if False else None
    head = []
    i = 0
    while i < len(node) and not isinstance(node[i], list):
        head.append(node[i]); i += 1
    s = '(' + ' '.join(head)
    for c in node[i:]:
        s += '\n' + '\t' * (ind + 1) + (dump(c, ind + 1) if isinstance(c, list) else c)
    return s + '\n' + '\t' * ind + ')'

class Libs:
    def __init__(self, dirs):
        self.dirs = dirs; self.cache = {}
    def lib(self, name):
        if name not in self.cache:
            for d in self.dirs:
                p = os.path.join(d, name + '.kicad_sym')
                if os.path.exists(p):
                    root = parse(open(p).read())[0]
                    self.cache[name] = {unq(s[1]): s for s in find(root, 'symbol')}
                    break
            else:
                raise KeyError(name)
        return self.cache[name]
    def get(self, lib_id):
        """Flattened symbol definition named lib_id (handles extends)."""
        lib, name = lib_id.split(':')
        syms = self.lib(lib)
        s = syms[name]
        ext = first(s, 'extends')
        if ext:
            parent = self.get(lib + ':' + unq(ext[1]))
            pname = unq(ext[1])
            props = {unq(p[1]): p for p in find(s, 'property')}
            body = []
            for c in parent[2:]:
                if isinstance(c, list) and c[0] == 'property' and unq(c[1]) in props:
                    body.append(props.pop(unq(c[1])))
                elif isinstance(c, list) and c[0] == 'symbol':
                    sub = list(c); sub[1] = q(unq(c[1]).replace(pname, name, 1)); body.append(sub)
                else:
                    body.append(c)
            # remaining child-only properties go after the parent's
            idx = max(i for i, c in enumerate(body) if isinstance(c, list) and c[0] == 'property') + 1
            body[idx:idx] = list(props.values())
            s = ['symbol', q(name)] + body
        out = list(s); out[1] = q(lib_id)
        return out
    def pins(self, lib_id):
        s = self.get(lib_id)
        res = []
        for sub in find(s, 'symbol'):
            for p in find(sub, 'pin'):
                at = first(p, 'at')
                res.append(dict(num=unq(first(p, 'number')[1]), name=unq(first(p, 'name')[1]),
                                type=p[1], x=float(at[1]), y=float(at[2]), rot=float(at[3]),
                                hidden=['hide', 'yes'] in p))
        return res

class Sch:
    def __init__(self, libs, project, title, paper='A3', **tb):
        self.libs = libs; self.project = project
        self.root = uid('root', project)
        self.paper = paper; self.title = title; self.tb = tb
        self.syms = []; self.items = []; self.used = {}
        self.points = {}      # point -> set of node ids (for expected connectivity)
        self.uf = {}
        self.wires = []
        self.nc = []
    # ---- union find over connection points ----
    def _f(self, a):
        self.uf.setdefault(a, a)
        while self.uf[a] != a:
            self.uf[a] = self.uf[self.uf[a]]; a = self.uf[a]
        return a
    def _u(self, a, b): self.uf[self._f(a)] = self._f(b)

    def sym(self, lib_id, ref, value, x, y, rot=0, fp=None, lcsc=None, dnp=False, desc=None,
            fields=None, in_bom=True, ref_at=None, val_at=None, mirror=None):
        if lib_id not in self.used: self.used[lib_id] = self.libs.get(lib_id)
        s = Sym(self, lib_id, ref, value, x, y, rot, fp, lcsc, dnp, desc, fields or {}, in_bom, ref_at, val_at, mirror)
        self.syms.append(s)
        for p in s.pins:
            self._u(('pin', ref, p['num']), ('pt', s.pt(p['num'])))
        return s

    def wire(self, *pts):
        pts = [tuple(map(lambda v: round(v, 3), p)) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b: continue
            assert a[0] == b[0] or a[1] == b[1], ('non-orthogonal wire', a, b)
            self.wires.append((a, b))
        return pts[-1]

    def label(self, name, at, rot=0):
        at = tuple(round(v, 3) for v in at)
        self.items.append(('label', name, at, rot))
        self._u(('pt', at), ('net', name))

    def power(self, lib_id, at, rot=0, ref='#PWR'):
        n = sum(1 for s in self.syms if s.ref.startswith('#')) + 1
        r = ('#FLG' if 'PWR_FLAG' in lib_id else '#PWR') + '%03d' % n
        s = self.sym(lib_id, r, None, at[0], at[1], rot, in_bom=False)
        if 'PWR_FLAG' not in lib_id:
            self._u(('pt', tuple(round(v, 3) for v in at)), ('net', s.value))
        return s

    def noconnect(self, at):
        self.nc.append(tuple(round(v, 3) for v in at))

    def text(self, s, at, size=1.27, justify=None):
        self.items.append(('text', s, at, size, justify))

    # ---- geometry: link points lying on wires ----
    def _resolve(self):
        pts = set()
        for a, b in self.wires: pts.add(a); pts.add(b)
        for s in self.syms:
            for p in s.pins: pts.add(s.pt(p['num']))
        for it in self.items:
            if it[0] == 'label': pts.add(it[2])
        self.junctions = []
        def on(p, a, b):
            if a[0] == b[0] == p[0]: return min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
            if a[1] == b[1] == p[1]: return min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
            return False
        # split wires at every connection point lying inside them, so that every
        # connection in the file is an endpoint-to-endpoint one
        split = []
        for a, b in self.wires:
            inner = sorted((p for p in pts if on(p, a, b) and p != a and p != b),
                           key=lambda p: abs(p[0] - a[0]) + abs(p[1] - a[1]))
            seq = [a] + inner + [b]
            split += list(zip(seq, seq[1:]))
        self.wires = list(dict.fromkeys(split))
        deg = {}
        for a, b in self.wires:
            self._u(('pt', a), ('pt', b))
            for p in pts:
                if on(p, a, b):
                    self._u(('pt', p), ('pt', a))
                    if p != a and p != b: deg[p] = deg.get(p, 0) + 2
            deg[a] = deg.get(a, 0) + 1; deg[b] = deg.get(b, 0) + 1
        pinpts = {s.pt(p['num']) for s in self.syms for p in s.pins}
        for p, d in deg.items():
            if d + (1 if p in pinpts else 0) >= 3: self.junctions.append(p)

    def expected_nets(self):
        """{frozenset((ref,pin))} groups that should be connected."""
        if not hasattr(self, 'junctions'): self._resolve()
        groups = {}
        for k in list(self.uf):
            if k[0] == 'pin' and not k[1].startswith('#'):
                groups.setdefault(self._f(k), set()).add((k[1], k[2]))
        names = {}
        for k in list(self.uf):
            if k[0] == 'net': names.setdefault(self._f(k), set()).add(k[1])
        return [(names.get(r, set()), g) for r, g in groups.items()]

    # ---- output ----
    def write(self, path):
        if not hasattr(self, 'junctions'): self._resolve()
        o = []
        o.append('(kicad_sch\n\t(version 20260306)\n\t(generator "eeschema")\n\t(generator_version "10.0")')
        o.append('\t(uuid %s)\n\t(paper %s)' % (q(self.root), q(self.paper) if isinstance(self.paper, str) else '"User" %g %g' % self.paper))
        tb = '\t(title_block\n\t\t(title %s)' % q(self.title)
        for k in ('date', 'rev', 'company'):
            if k in self.tb: tb += '\n\t\t(%s %s)' % (k, q(self.tb[k]))
        for i, c in enumerate(self.tb.get('comments', []), 1):
            tb += '\n\t\t(comment %d %s)' % (i, q(c))
        o.append(tb + '\n\t)')
        o.append('\t(lib_symbols')
        for lid, s in sorted(self.used.items()):
            o.append('\t\t' + dump(s, 2))
        o.append('\t)')
        for p in sorted(set(self.junctions)):
            o.append('\t(junction\n\t\t(at %s %s)\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid %s)\n\t)' % (num(p[0]), num(p[1]), q(uid('j', p))))
        for p in self.nc:
            o.append('\t(no_connect\n\t\t(at %s %s)\n\t\t(uuid %s)\n\t)' % (num(p[0]), num(p[1]), q(uid('nc', p))))
        for i, (a, b) in enumerate(self.wires):
            o.append('\t(wire\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid %s)\n\t)'
                     % (num(a[0]), num(a[1]), num(b[0]), num(b[1]), q(uid('w', i, a, b))))
        for it in self.items:
            if it[0] == 'label':
                _, name, at, rot = it
                just = {0: 'left bottom', 90: 'left bottom', 180: 'right bottom', 270: 'right bottom'}[rot]
                o.append('\t(label %s\n\t\t(at %s %s %d)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify %s)\n\t\t)\n\t\t(uuid %s)\n\t)'
                         % (q(name), num(at[0]), num(at[1]), rot, just, q(uid('l', name, at))))
            elif it[0] == 'text':
                _, s, at, size, justify = it
                j = '\n\t\t\t(justify %s)' % justify if justify else ''
                o.append('\t(text %s\n\t\t(exclude_from_sim no)\n\t\t(at %s %s 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size %s %s)\n\t\t\t)%s\n\t\t)\n\t\t(uuid %s)\n\t)'
                         % (q(s), num(at[0]), num(at[1]), num(size), num(size), j, q(uid('t', s, at))))
        for s in self.syms: o.append(s.emit())
        o.append('\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)\n')
        open(path, 'w').write('\n'.join(o))

def prop(name, value, x, y, rot=0, hide=False, justify=None):
    h = '\n\t\t\t(hide yes)' if hide else ''
    j = '\n\t\t\t\t(justify %s)' % justify if justify else ''
    return ('\t\t(property %s %s\n\t\t\t(at %s %s %d)%s\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n'
            '\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)%s\n\t\t\t)\n\t\t)') % (q(name), q(value), num(x), num(y), rot, h, j)

class Sym:
    def __init__(self, sch, lib_id, ref, value, x, y, rot, fp, lcsc, dnp, desc, fields, in_bom, ref_at, val_at, mirror=None):
        assert not mirror or (mirror == 'y' and rot == 0)   # left-right flip only
        self.mirror = mirror; self.sch = sch; self.lib_id = lib_id; self.ref = ref; self.x = x; self.y = y; self.rot = rot
        d = sch.used[lib_id]
        self.dprops = {unq(p[1]): unq(p[2]) for p in find(d, 'property')}
        self.value = value if value is not None else self.dprops.get('Value', '')
        self.fp = fp if fp is not None else self.dprops.get('Footprint', '')
        self.lcsc = lcsc; self.dnp = dnp; self.desc = desc; self.fields = fields; self.in_bom = in_bom
        self.ref_at = ref_at; self.val_at = val_at
        self.pins = sch.libs.pins(lib_id)
        self.bynum = {p['num']: p for p in self.pins}
        self.byname = {}
        for p in self.pins: self.byname.setdefault(p['name'], p)

    def _xf(self, px, py):
        if self.mirror: px = -px
        a = math.radians(self.rot)
        rx = px * math.cos(a) - py * math.sin(a)
        ry = px * math.sin(a) + py * math.cos(a)
        return (round(self.x + rx, 3), round(self.y - ry, 3))

    def pt(self, key):
        p = self.bynum.get(key) or self.byname[key]
        return self._xf(p['x'], p['y'])
    __getitem__ = pt

    def emit(self):
        ux = uid('s', self.ref)
        isp = self.ref.startswith('#')
        L = []
        L.append('\t(symbol\n\t\t(lib_id %s)\n\t\t(at %s %s %d)%s\n\t\t(unit 1)\n\t\t(body_style 1)\n\t\t(exclude_from_sim no)'
                 % (q(self.lib_id), num(self.x), num(self.y), self.rot, '\n\t\t(mirror y)' if self.mirror else ''))
        L.append('\t\t(in_bom %s)\n\t\t(on_board %s)\n\t\t(in_pos_files %s)\n\t\t(dnp %s)\n\t\t(uuid %s)'
                 % ('yes' if self.in_bom else 'no', 'no' if isp else 'yes', 'no' if isp else 'yes',
                    'yes' if self.dnp else 'no', q(ux)))
        # field placement
        vert = self.rot in (0, 180)
        fa = 0 if vert else 90
        if self.ref_at: rx, ry, rj = self.ref_at
        else: rx, ry, rj = self.x + 2.54, self.y - 1.27, 'left'
        if self.val_at: vx, vy, vj = self.val_at
        else: vx, vy, vj = rx, ry + 2.54, rj
        if self.rot in (90, 180):  # KiCad flips justification when the net text angle is 180
            fl = {'left': 'right', 'right': 'left'}
            rj = fl.get(rj, rj); vj = fl.get(vj, vj)
        if isp:
            L.append(prop('Reference', self.ref, self.x, self.y + 5, hide=True))
            up = self.dprops.get('Value', '').startswith(('+', 'V', 'DAC_')) or 'PWR_FLAG' in self.lib_id
            d = 3.81 if self.rot in (0, 180) else 2.8
            vx_, vy_ = {0: (0, -d), 180: (0, d), 90: (-d, 0), 270: (d, 0)}[self.rot]
            if not up: vx_, vy_ = -vx_, -vy_
            pj = None if vx_ == 0 else ('right' if vx_ < 0 else 'left')
            if pj and self.rot in (90, 180): pj = {'left': 'right', 'right': 'left'}[pj]
            L.append(prop('Value', self.value, self.x + vx_, self.y + vy_, rot=fa, justify=pj))
        else:
            L.append(prop('Reference', self.ref, rx, ry, rot=fa, justify=rj))
            L.append(prop('Value', self.value, vx, vy, rot=fa, justify=vj))
        L.append(prop('Footprint', self.fp, self.x, self.y, hide=True))
        L.append(prop('Datasheet', self.dprops.get('Datasheet', ''), self.x, self.y, hide=True))
        L.append(prop('Description', self.desc or self.dprops.get('Description', ''), self.x, self.y, hide=True))
        if self.lcsc: L.append(prop('LCSC', self.lcsc, self.x, self.y, hide=True))
        for k, v in self.fields.items(): L.append(prop(k, v, self.x, self.y, hide=True))
        for p in self.pins:
            L.append('\t\t(pin %s\n\t\t\t(uuid %s)\n\t\t)' % (q(p['num']), q(uid('p', self.ref, p['num']))))
        L.append('\t\t(instances\n\t\t\t(project %s\n\t\t\t\t(path %s\n\t\t\t\t\t(reference %s)\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)'
                 % (q(self.sch.project), q('/' + self.sch.root), q(self.ref)))
        return '\n'.join(L)
