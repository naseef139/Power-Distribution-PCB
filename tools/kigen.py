"""Tiny KiCad 7-format schematic generator: places symbols and connects pins with labels."""
import re, uuid as _uuid
_UC = 0

KLIB = "/usr/share/kicad/symbols/"
PROJECT = "manriix-power"


def U():
    global _UC
    _UC += 1
    return str(_uuid.uuid5(_uuid.NAMESPACE_URL, 'manriix-power/%d' % _UC))


def _block(text, start):
    d = 0
    for j in range(start, len(text)):
        if text[j] == "(":
            d += 1
        elif text[j] == ")":
            d -= 1
            if d == 0:
                return text[start:j + 1]
    raise ValueError("unbalanced")


_libcache = {}


def lib_symbol(lib, name):
    """Return (block_with_prefixed_name, pins) for a KiCad library symbol (no 'extends')."""
    if lib not in _libcache:
        _libcache[lib] = open(KLIB + lib + ".kicad_sym").read()
    s = _libcache[lib]
    i = s.find('(symbol "%s"' % name)
    if i < 0:
        raise KeyError(name)
    b = _block(s, i)
    assert "(extends" not in b, name
    b = b.replace('(symbol "%s"' % name, '(symbol "%s:%s"' % (lib, name), 1)
    return b, parse_pins(b)


def parse_pins(b):
    pins = {}
    for m in re.finditer(r'\(pin (\w+) \w+ \(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "([^"]*)"', b, re.S):
        pins.setdefault(m.group(5), (float(m.group(2)), float(m.group(3)), int(m.group(4))))
    return pins


def custom_ic(lib_name, ref, left, right, width=25.4, footprint="", datasheet="", desc="", top=None, bottom=None):
    """left/right: list of (number, name, type) or None for a gap. Returns (block, pins)."""
    n = max(len(left), len(right))
    h = (n + 1) * 2.54
    y0 = h / 2 - 2.54
    w2 = width / 2
    lines = []
    def pin(typ, x, y, ang, name, num, hide=False):
        lines.append('      (pin %s line (at %.2f %.2f %d) (length 2.54)%s\n        (name "%s" (effects (font (size 1.27 1.27))))\n        (number "%s" (effects (font (size 1.27 1.27))))\n      )'
                     % (typ, x, y, ang, " hide" if hide else "", name, num))
    for i, p in enumerate(left):
        if p:
            for k, num in enumerate(p[0].split(",")):
                pin(p[2], -w2 - 2.54, y0 - i * 2.54, 0, p[1], num, hide=k > 0)
    for i, p in enumerate(right):
        if p:
            for k, num in enumerate(p[0].split(",")):
                pin(p[2], w2 + 2.54, y0 - i * 2.54, 180, p[1], num, hide=k > 0)
    name = lib_name.split(":")[1]
    blk = '''(symbol "%s" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
    (property "Reference" "%s" (at 0 %.2f 0) (effects (font (size 1.27 1.27))))
    (property "Value" "%s" (at 0 %.2f 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "%s" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "%s" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "ki_description" "%s" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "%s_0_1"
      (rectangle (start %.2f %.2f) (end %.2f %.2f) (stroke (width 0.254) (type default)) (fill (type background)))
    )
    (symbol "%s_1_1"
%s
    )
  )''' % (lib_name, ref, h / 2 + 1.27, name, -h / 2 - 1.27, footprint, datasheet, desc, name,
          -w2, h / 2, w2, -h / 2, name, "\n".join(lines))
    return blk, parse_pins(blk)


class Sheet:
    def __init__(self, title, fname, page, sheet_uuid=None, root_uuid=None, size="A3"):
        self.title, self.fname, self.page = title, fname, page
        self.uuid = sheet_uuid or U()
        self.root_uuid = root_uuid
        self.size = size
        self.libs = {}
        self.items = []
        self.globals = set()
        self.pwr = 0
        self.pwr_base = 0

    def path(self):
        return "/" + self.root_uuid + ("" if self.uuid == self.root_uuid else "/" + self.uuid)

    def add_lib(self, lib_id, block, pins):
        self.libs[lib_id] = (block, pins)

    def label_at(self, net, x, y, pang):
        lang = {0: 180, 180: 0, 90: 270, 270: 90}[pang]
        just = {0: "left", 180: "right", 90: "left", 270: "right"}[lang]
        if net == "NC":
            self.items.append('(no_connect (at %.2f %.2f) (uuid %s))' % (x, y, U()))
        elif net == "GND":
            self.power("power:GND", x, y)
        elif net in self.globals:
            self.items.append('(global_label "%s" (shape bidirectional) (at %.2f %.2f %d) (fields_autoplaced)\n    (effects (font (size 1.27 1.27)) (justify %s))\n    (uuid %s)\n    (property "Intersheetrefs" "${INTERSHEET_REFS}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))\n  )'
                              % (net, x, y, lang, just, U()))
        else:
            self.items.append('(label "%s" (at %.2f %.2f %d) (fields_autoplaced)\n    (effects (font (size 1.27 1.27)) (justify %s bottom))\n    (uuid %s)\n  )'
                              % (net, x, y, lang, just, U()))

    def power(self, lib_id, x, y):
        self.pwr += 1
        ref = "#PWR%04d" % (self.pwr_base + self.pwr)
        self.items.append(self._sym(lib_id, ref, lib_id.split(":")[1], "", "", x, y, {"1": None}, hide_ref=True))

    def flag(self, net, x, y):
        """PWR_FLAG on a net, with a label at its pin."""
        self.pwr += 1
        ref = "#FLG%04d" % (self.pwr_base + self.pwr)
        self.items.append(self._sym("power:PWR_FLAG", ref, "PWR_FLAG", "", "", x, y, {"1": None}, hide_ref=True))
        self.label_at(net, x, y, 90)

    def _sym(self, lib_id, ref, value, fp, ds, x, y, pins, hide_ref=False, extra=None, mirror=None):
        props = [
            '(property "Reference" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))%s))' % (ref, x + 2.54, y - 5.08, " hide" if hide_ref else ""),
            '(property "Value" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))%s))' % (value, x + 2.54, y + 5.08, " hide" if hide_ref else ""),
            '(property "Footprint" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (fp, x, y),
            '(property "Datasheet" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (ds or "~", x, y),
        ]
        for k, v in (extra or {}).items():
            props.append('(property "%s" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (k, v, x, y))
        pinlines = "\n    ".join('(pin "%s" (uuid %s))' % (n, U()) for n in pins)
        return '''(symbol (lib_id "%s") (at %.2f %.2f 0) (unit 1)
    (in_bom yes) (on_board yes) (dnp no) (uuid %s)
    %s
    %s
    (instances (project "%s" (path "%s" (reference "%s") (unit 1))))
  )''' % (lib_id, x, y, U(), "\n    ".join(props), pinlines, PROJECT, self.path(), ref)

    def part(self, lib_id, ref, value, x, y, nets, fp="", ds="", extra=None):
        block, pins = self.libs[lib_id]
        for num in nets:
            assert num in pins, (ref, num, list(pins))
        missing = [n for n in pins if n not in nets]
        assert not missing, (ref, "unassigned pins", missing)
        if not fp:
            m = re.search(r'property "Footprint" "([^"]*)"', block)
            fp = m.group(1) if m else ""
        self.items.append(self._sym(lib_id, ref, value, fp, ds, x, y, pins, extra=extra))
        done = set()
        for num, net in nets.items():
            px, py, pa = pins[num]
            key = (round(px, 2), round(py, 2))
            if key in done:
                continue
            done.add(key)
            self.label_at(net, x + px, y - py, pa)

    def text(self, s, x, y, size=1.27):
        s = s.replace('"', "'").replace("\n", "\\n")
        self.items.append('(text "%s" (at %.2f %.2f 0)\n    (effects (font (size %.2f %.2f)) (justify left top))\n    (uuid %s)\n  )' % (s, x, y, size, size, U()))

    def raw(self, s):
        self.items.append(s)

    def render(self, extra_tail=""):
        libs = "\n  ".join(b for b, _ in self.libs.values())
        return '''(kicad_sch (version 20230121) (generator eeschema)
  (uuid %s)
  (paper "%s")
  (title_block
    (title "%s")
    (date "2026-12-01")
    (rev "A-draft")
    (company "Manriix AMR")
    (comment 1 "Power distribution board - values per TI datasheets, see notes")
  )
  (lib_symbols
  %s
  )
  %s
%s)
''' % (self.uuid, self.size, self.title, libs, "\n  ".join(self.items), extra_tail)
