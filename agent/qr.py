# -*- coding: utf-8 -*-
"""
Encoder de QR Code 100% stdlib (modo byte, correção de erro nível M,
versões 1 a 10). Escrito do zero para o Deck Web — sem dependências.

Uso:
    from qr import make_qr
    matrix = make_qr("http://192.168.0.10:8765/")  # lista de listas de bool
    svg = qr_svg(matrix)                            # SVG pronto p/ embutir
    txt = qr_terminal(matrix)                       # blocos p/ o console
"""

# ---------------------------------------------------------------- tabelas GF
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _rs_gen(n):
    """Polinômio gerador Reed-Solomon com n palavras de correção.
    Coeficientes em ordem descendente: poly[0] é o de maior grau (vale 1).
    g(x) = (x - a^0)(x - a^1)...(x - a^(n-1)) em GF(256)."""
    poly = [1]
    for i in range(n):
        a = _EXP[i]
        nxt = [0] * (len(poly) + 1)
        for j in range(len(nxt)):
            val = 0
            if j < len(poly):
                val ^= poly[j]
            if j - 1 >= 0:
                val ^= _gf_mul(a, poly[j - 1])
            nxt[j] = val
        poly = nxt
    return poly


def _rs_ec(data, n):
    gen = _rs_gen(n)  # gen[0] é o coef. de maior grau (vale 1)
    rem = [0] * n
    for b in data:
        factor = b ^ rem[0]
        rem = rem[1:] + [0]
        if factor:
            for i in range(n):
                rem[i] ^= _gf_mul(gen[i + 1], factor)
    return rem


# ------------------------------------------- tabela de blocos (ECC nível M)
# versão: (ec_por_bloco, [(n_blocos, dados_por_bloco), ...])
_EC_M = {
    1: (10, [(1, 16)]),
    2: (16, [(1, 28)]),
    3: (26, [(1, 44)]),
    4: (18, [(2, 32)]),
    5: (24, [(2, 43)]),
    6: (16, [(4, 27)]),
    7: (18, [(4, 31)]),
    8: (22, [(2, 38), (2, 39)]),
    9: (22, [(3, 36), (2, 37)]),
    10: (26, [(4, 43), (1, 44)]),
}
_ALIGN = {
    1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30],
    6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46],
    10: [6, 28, 50],
}
_REMAINDER = {1: 0, 2: 7, 3: 7, 4: 7, 5: 7, 6: 7, 7: 0, 8: 0, 9: 0, 10: 0}


def _data_capacity_bits(version):
    ec, groups = _EC_M[version]
    total_data = sum(n * d for n, d in groups)
    return total_data * 8


def _encode_data(payload, version):
    """Monta o fluxo de bits de dados já com terminador e padding."""
    raw = payload.encode("utf-8")
    bits = []

    def put(val, n):
        for i in range(n - 1, -1, -1):
            bits.append((val >> i) & 1)

    put(0b0100, 4)  # modo byte
    put(len(raw), 8 if version <= 9 else 16)
    for b in raw:
        put(b, 8)
    cap = _data_capacity_bits(version)
    if len(bits) > cap:
        raise ValueError("conteúdo grande demais para a versão %d" % version)
    put(0, min(4, cap - len(bits)))  # terminador
    while len(bits) % 8:
        bits.append(0)
    pads = (0xEC, 0x11)
    i = 0
    while len(bits) < cap:
        put(pads[i % 2], 8)
        i += 1
    out = []
    for i in range(0, len(bits), 8):
        v = 0
        for bit in bits[i:i + 8]:
            v = (v << 1) | bit
        out.append(v)
    return out


def _interleave(data, version):
    ec_len, groups = _EC_M[version]
    blocks = []
    pos = 0
    for count, dlen in groups:
        for _ in range(count):
            block = data[pos:pos + dlen]
            pos += dlen
            blocks.append((block, _rs_ec(block, ec_len)))
    result = []
    max_data = max(len(b[0]) for b in blocks)
    for i in range(max_data):
        for block, _ in blocks:
            if i < len(block):
                result.append(block[i])
    for i in range(ec_len):
        for _, ec in blocks:
            result.append(ec[i])
    # bits restantes
    bits = []
    for b in result:
        for i in range(7, -1, -1):
            bits.append((b >> i) & 1)
    bits.extend([0] * _REMAINDER[version])
    return bits


# ------------------------------------------------------------------- matriz
def _blank(version):
    size = 17 + 4 * version
    m = [[None] * size for _ in range(size)]
    return m


def _place_finder(m, r0, c0):
    size = len(m)
    for dr in range(-1, 8):
        for dc in range(-1, 8):
            r, c = r0 + dr, c0 + dc
            if 0 <= r < size and 0 <= c < size:
                dark = (0 <= dr <= 6 and dc in (0, 6)) or \
                       (0 <= dc <= 6 and dr in (0, 6)) or \
                       (2 <= dr <= 4 and 2 <= dc <= 4)
                m[r][c] = bool(dark)


def _build_base(version):
    m = _blank(version)
    size = len(m)
    _place_finder(m, 0, 0)
    _place_finder(m, 0, size - 7)
    _place_finder(m, size - 7, 0)
    # padrões de alinhamento (ANTES da temporização: um padrão centrado
    # sobre a linha/coluna 6 substitui a temporização naquele trecho)
    centers = _ALIGN[version]
    for r in centers:
        for c in centers:
            if m[r][c] is not None:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    m[r + dr][c + dc] = (max(abs(dr), abs(dc)) != 1)
    # temporização (não sobrescreve o que já existe)
    for i in range(8, size - 8):
        if m[6][i] is None:
            m[6][i] = (i % 2 == 0)
        if m[i][6] is None:
            m[i][6] = (i % 2 == 0)
    # módulo escuro
    m[4 * version + 9][8] = True
    # reservar áreas de formato
    for i in range(9):
        if m[8][i] is None:
            m[8][i] = False
        if m[i][8] is None:
            m[i][8] = False
    for i in range(8):
        if m[8][size - 1 - i] is None:
            m[8][size - 1 - i] = False
        if m[size - 1 - i][8] is None:
            m[size - 1 - i][8] = False
    m[8][size - 8] = True  # canto do formato (sempre escuro na cópia)
    # informação de versão (versão >= 7)
    if version >= 7:
        for i in range(18):
            bit = _version_bit(version, i)
            m[i // 3][size - 11 + i % 3] = bit
            m[size - 11 + i % 3][i // 3] = bit
    return m


def _version_bit(version, i):
    # 18 bits: 6 da versão + 12 de BCH (gerador 0x1F25)
    rem = version
    for _ in range(12):
        rem = (rem << 1) ^ (0x1F25 if (rem >> 11) & 1 else 0)
        rem &= 0x1FFF
    bits18 = (version << 12) | (rem & 0xFFF)
    return bool((bits18 >> i) & 1)


def _format_bits(mask):
    data = (0b00 << 3) | mask  # nível M = 00
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ (0x537 if (rem >> 9) & 1 else 0)
        rem &= 0x3FF
    fmt = ((data << 10) | rem) ^ 0x5412
    return fmt


def _place_format(m, mask):
    size = len(m)
    fmt = _format_bits(mask)
    # gravado do bit mais significativo (bit 14) ao menos significativo
    bits = [bool((fmt >> (14 - i)) & 1) for i in range(15)]
    # primeira cópia (canto superior esquerdo)
    pos1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
            (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    for (r, c), b in zip(pos1, bits):
        m[r][c] = b
    # segunda cópia (dividida)
    pos2 = [(size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8),
            (size - 5, 8), (size - 6, 8), (size - 7, 8),
            (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5),
            (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1)]
    for (r, c), b in zip(pos2, bits):
        m[r][c] = b


_MASKS = [
    lambda r, c: (r + c) % 2 == 0,
    lambda r, c: r % 2 == 0,
    lambda r, c: c % 3 == 0,
    lambda r, c: (r + c) % 3 == 0,
    lambda r, c: (r // 2 + c // 3) % 2 == 0,
    lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
    lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0,
    lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0,
]


def _place_data(m, bits, mask):
    size = len(m)
    fn = _MASKS[mask]
    idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for c in (col, col - 1):
                if m[r][c] is None:
                    bit = bits[idx] if idx < len(bits) else 0
                    idx += 1
                    m[r][c] = bool(bit) ^ fn(r, c)
        col -= 2
        upward = not upward


def _penalty(m):
    size = len(m)
    score = 0

    def runs(line):
        s = 0
        run = 1
        for i in range(1, len(line) + 1):
            if i < len(line) and line[i] == line[i - 1]:
                run += 1
            else:
                if run >= 5:
                    s += 3 + (run - 5)
                run = 1
        return s

    cols = [[m[r][c] for r in range(size)] for c in range(size)]
    for line in m:
        score += runs(line)
    for line in cols:
        score += runs(line)
    # blocos 2x2
    for r in range(size - 1):
        for c in range(size - 1):
            if m[r][c] == m[r][c + 1] == m[r + 1][c] == m[r + 1][c + 1]:
                score += 3
    # padrão 1011101 com 4 claros ao redor
    pat1 = [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1]
    pat2 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0]

    def pat_count(line):
        s = 0
        vals = [1 if v else 0 for v in line]
        for i in range(len(vals) - 10):
            if vals[i:i + 11] == pat1 or vals[i:i + 11] == pat2:
                s += 40
        return s

    for line in m:
        score += pat_count(line)
    for line in cols:
        score += pat_count(line)
    # proporção de módulos escuros
    dark = sum(sum(1 for v in row if v) for row in m)
    total = size * size
    k = int(abs(dark * 20 - total * 10) / total)
    score += k * 10
    return score


def make_qr(payload):
    """Retorna a matriz do QR (lista de listas de bool, True = escuro)."""
    raw_len = len(payload.encode("utf-8"))
    version = None
    for v in range(1, 11):
        cap_bits = _data_capacity_bits(v)
        count_bits = 8 if v <= 9 else 16
        if 4 + count_bits + raw_len * 8 <= cap_bits:
            version = v
            break
    if version is None:
        raise ValueError("conteúdo grande demais (máx. ~200 caracteres)")
    data = _encode_data(payload, version)
    bits = _interleave(data, version)
    best, best_score = None, None
    for mask in range(8):
        m = _build_base(version)
        _place_data(m, bits, mask)
        _place_format(m, mask)
        filled = [[bool(v) for v in row] for row in m]
        s = _penalty(filled)
        if best_score is None or s < best_score:
            best, best_score = filled, s
    return best


def qr_svg(matrix, scale=8, border=4):
    size = len(matrix)
    total = (size + 2 * border) * scale
    rects = []
    for r, row in enumerate(matrix):
        for c, v in enumerate(row):
            if v:
                rects.append('<rect x="%d" y="%d" width="%d" height="%d"/>' % (
                    (c + border) * scale, (r + border) * scale, scale, scale))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d"><rect width="%d" height="%d" fill="#ffffff"/>'
            '<g fill="#000000">%s</g></svg>' % (
                total, total, total, total, total, total, "".join(rects)))


def qr_terminal(matrix, border=2):
    """Renderiza com blocos Unicode (2 linhas por célula) p/ o console."""
    size = len(matrix)
    lines = []
    rows = range(-border, size + border, 2)
    for r in rows:
        line = ""
        for c in range(-border, size + border):
            def dark(rr, cc):
                if 0 <= rr < size and 0 <= cc < size:
                    return matrix[rr][cc]
                return False
            top = dark(r, c)
            bottom = dark(r + 1, c)
            if top and bottom:
                line += "█"
            elif top:
                line += "▀"
            elif bottom:
                line += "▄"
            else:
                line += " "
        lines.append(line)
    return "\n".join(lines)
