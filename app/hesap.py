"""Güvenli hesap makinesi: küçük modeller aritmetikte hata yaptığı için kesin hesap burada yapılır (eval kullanılmaz)."""
import ast
import math
import operator
import re

_IKILI = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_TEKLI = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_KARS = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge, ast.Eq: operator.eq, ast.NotEq: operator.ne}
FONK = {
    "sqrt": math.sqrt, "karekok": math.sqrt, "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
    "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh, "atan2": math.atan2, "hypot": math.hypot,
    "log": math.log, "ln": math.log, "log10": math.log10, "log2": math.log2, "exp": math.exp,
    "floor": math.floor, "ceil": math.ceil, "trunc": math.trunc, "round": round, "abs": abs,
    "min": min, "max": max, "sum": lambda *a: sum(a[0]) if len(a) == 1 and isinstance(a[0], (list, tuple)) else sum(a),
    "factorial": lambda n: math.factorial(_sinir(int(n), 3000)), "gcd": math.gcd, "lcm": math.lcm,
    "comb": math.comb, "perm": math.perm, "radians": math.radians, "degrees": math.degrees,
    "mean": lambda *a: (lambda l: sum(l) / len(l))(list(a[0]) if len(a) == 1 and isinstance(a[0], (list, tuple)) else list(a)),
}
SABIT = {"pi": math.pi, "e": math.e, "tau": math.tau, "inf": math.inf}


def _sinir(n, s):
    if abs(n) > s:
        raise ValueError("number too large")
    return n


def _degerlendir(d):
    if isinstance(d, ast.Expression):
        return _degerlendir(d.body)
    if isinstance(d, ast.Constant) and isinstance(d.value, (int, float, complex)) and not isinstance(d.value, bool):
        return d.value
    if isinstance(d, ast.BinOp) and type(d.op) in _IKILI:
        a, b = _degerlendir(d.left), _degerlendir(d.right)
        if isinstance(d.op, ast.Pow) and abs(b) > 10000:
            raise ValueError("exponent too large")
        if isinstance(d.op, ast.Pow) and isinstance(a, int) and isinstance(b, int) and abs(a) > 1 and b * math.log2(abs(a)) > 100000:
            raise ValueError("result too large")
        return _IKILI[type(d.op)](a, b)
    if isinstance(d, ast.UnaryOp) and type(d.op) in _TEKLI:
        return _TEKLI[type(d.op)](_degerlendir(d.operand))
    if isinstance(d, ast.Compare) and len(d.ops) == 1 and type(d.ops[0]) in _KARS:
        return _KARS[type(d.ops[0])](_degerlendir(d.left), _degerlendir(d.comparators[0]))
    if isinstance(d, ast.Name) and d.id in SABIT:
        return SABIT[d.id]
    if isinstance(d, (ast.List, ast.Tuple)):
        return [_degerlendir(x) for x in d.elts]
    if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id in FONK and not d.keywords:
        return FONK[d.func.id](*[_degerlendir(a) for a in d.args])
    raise ValueError(f"desteklenmeyen ifade: {ast.dump(d)[:60]}")


def _hazirla(ifade):
    s = ifade.strip().strip("`").strip()
    s = s.replace("×", "*").replace("÷", "/").replace("−", "-").replace("^", "**").replace("√", "sqrt")
    s = re.sub(r"(?<=\d)\s*[xX]\s*(?=\d)", "*", s)          # 3 x 4
    if not re.search(r"[A-Za-z]", s):                        # fonksiyon yoksa 3,5 -> 3.5 ve 1.250.000 -> 1250000
        binlik = re.compile(r"\b\d{1,3}(?:\.\d{3})+(?!\d)")
        if re.search(r"\d,\d", s) or re.search(r"\b\d{1,3}(?:\.\d{3}){2,}(?!\d)", s):
            s = binlik.sub(lambda m: m.group(0).replace(".", ""), s)
        s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*%\s*(?=$|[)+\-*/])", r"(\1/100)", s)  # 18% -> 0.18
    s = re.sub(r"%\s*(\d+(?:\.\d+)?)", r"(\1/100)", s)       # %18 (Türkçe yazım)
    s = re.sub(r"\s*=\s*\??\s*$", "", s)                     # sondaki "=" / "= ?"
    return s


def bicimle(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, list):
        return "[" + ", ".join(bicimle(v) for v in x) + "]"
    if isinstance(x, float):
        if x.is_integer() and abs(x) < 1e16:
            return str(int(x))
        return f"{x:.12g}"
    return str(x)


def hesapla(ifade):
    """-> sonuç metni. Hata durumunda ValueError."""
    s = _hazirla(ifade)
    if not s or len(s) > 500:
        raise ValueError("expression empty or too long")
    try:
        agac = ast.parse(s, mode="eval")
    except SyntaxError:
        raise ValueError("could not parse the expression")
    try:
        return bicimle(_degerlendir(agac))
    except ZeroDivisionError:
        raise ValueError("division by zero")
    except (OverflowError, MemoryError):
        raise ValueError("result too large")
    except TypeError as e:
        raise ValueError(f"invalid usage: {e}")
