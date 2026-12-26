# -*- coding: utf-8 -*-
"""Bộ tính biểu thức an toàn cho KHUÔN câu hỏi (core/tuong_tu.py). Khuôn có thể do AI viết nên chuỗi biểu thức là
dữ liệu không đáng tin: chỉ nhận số học trên các tên đã khai, không gọi được gì ngoài danh sách HAM.

    f = dich('sqrt(F*r**2/k)')      biên dịch một lần
    f({'F': 1.8e-4, 'r': .15, 'k': 9e9})   tính nhiều lần
    f.ten                           các tên biến mà biểu thức dùng

Mọi hằng số nguyên được đổi sang số thực trước khi tính, nên "9**9**9" báo tràn ngay thay vì treo máy.
So sánh bằng phải dùng bang(a, b). Dấu <, <=, >, >= đã tính tới sai số làm tròn: 0,06 − 0,05 >= 0,01 cho Đúng.
"""
import ast
import math

DAI_NHAT, NUT_NHIEU_NHAT = 400, 150


class LoiBieuThuc(ValueError):
    pass


def _tu_do(f):
    return lambda x: f(math.radians(x))


def _ra_do(f):
    return lambda x: math.degrees(f(x))


def bang(a, b, lech=1e-6):
    return abs(a - b) <= lech * max(abs(a), abs(b), 1e-300)


HAM = {k: getattr(math, k) for k in ('sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'sqrt', 'exp', 'log', 'log10', 'hypot')}
HAM.update(abs=abs, min=min, max=max, floor=math.floor, ceil=math.ceil, round=lambda x, n=0: round(x, int(n)),
           sind=_tu_do(math.sin), cosd=_tu_do(math.cos), tand=_tu_do(math.tan),          # góc tính bằng độ
           asind=_ra_do(math.asin), acosd=_ra_do(math.acos), atand=_ra_do(math.atan),
           bang=bang, dau=lambda x: (x > 0) - (x < 0))
HANG = {'pi': math.pi}

_NUT = (ast.Expression, ast.Name, ast.Load, ast.Constant, ast.BinOp, ast.UnaryOp, ast.Call, ast.Compare, ast.BoolOp, ast.IfExp,
        ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod, ast.USub, ast.UAdd, ast.Not, ast.And, ast.Or,
        ast.Lt, ast.LtE, ast.Gt, ast.GtE)


def _nho(a, b):
    return a < b and not bang(a, b, 1e-9)


_SS = {ast.Lt: ('_nho', 0), ast.GtE: ('_nho', 0), ast.Gt: ('_nho', 1), ast.LtE: ('_nho', 1)}      # a >= b là không (a < b)


class _ThucHoa(ast.NodeTransformer):
    def visit_Compare(self, n):
        self.generic_visit(n)
        trai, ra = n.left, []
        for op, phai in zip(n.ops, n.comparators):
            ten, dao = _SS[type(op)]
            x = ast.Call(ast.Name(ten, ast.Load()), [phai, trai] if dao else [trai, phai], [])
            ra.append(ast.UnaryOp(ast.Not(), x) if isinstance(op, (ast.GtE, ast.LtE)) else x)
            trai = phai
        return ast.copy_location(ra[0] if len(ra) == 1 else ast.BoolOp(ast.And(), ra), n)

    def visit_Constant(self, n):
        return n if isinstance(n.value, bool) else ast.copy_location(ast.Constant(float(n.value)), n)


class _Ham:
    __slots__ = ('ma', 'bt', 'ten')

    def __init__(self, ma, bt, ten):
        self.ma, self.bt, self.ten = ma, bt, ten

    def __call__(self, bien: dict):
        try:
            v = eval(self.ma, {'__builtins__': {}, '_nho': _nho, **HAM, **HANG, **bien})      # noqa: S307 — cây cú pháp đã lọc ở dich()
        except (ZeroDivisionError, OverflowError, ValueError, TypeError, NameError) as e:
            raise LoiBieuThuc(f'"{self.bt}": {e}') from None
        if isinstance(v, bool):
            return v
        if not isinstance(v, (int, float)) or not math.isfinite(v):
            raise LoiBieuThuc(f'"{self.bt}": không ra số thực')
        return float(v)


_DEM = {}


def dich(bt) -> _Ham:
    """Chuỗi → hàm tính. Ném LoiBieuThuc nếu có phép không cho phép."""
    bt = str(bt).strip()
    if bt in _DEM:
        return _DEM[bt]
    if not bt or len(bt) > DAI_NHAT:
        raise LoiBieuThuc('biểu thức trống hoặc quá dài')
    try:
        cay = ast.parse(bt, mode='eval')
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        raise LoiBieuThuc(f'"{bt}": sai cú pháp') from None
    nut = list(ast.walk(cay))
    if len(nut) > NUT_NHIEU_NHAT:
        raise LoiBieuThuc(f'"{bt[:60]}…": biểu thức quá phức tạp')
    ten, goi = set(), set()
    for n in nut:
        if isinstance(n, (ast.Eq, ast.NotEq)):
            raise LoiBieuThuc(f'"{bt}": so bằng phải dùng bang(a, b)')
        if not isinstance(n, _NUT):
            raise LoiBieuThuc(f'"{bt}": phép không cho phép ({type(n).__name__})')
        if isinstance(n, ast.Constant) and not isinstance(n.value, (int, float)):
            raise LoiBieuThuc(f'"{bt}": chỉ nhận số')
        if isinstance(n, ast.Call):
            if not isinstance(n.func, ast.Name) or n.func.id not in HAM or n.keywords:
                raise LoiBieuThuc(f'"{bt}": hàm không cho phép')
            goi.add(id(n.func))
    for n in nut:
        if isinstance(n, ast.Name):
            if n.id.startswith('_') or (n.id in HAM) != (id(n) in goi):
                raise LoiBieuThuc(f'"{bt}": tên "{n.id}" không dùng được ở đây')
            if n.id not in HAM and n.id not in HANG:
                ten.add(n.id)
    try:
        ma = compile(ast.fix_missing_locations(_ThucHoa().visit(cay)), '<khuon>', 'eval')
    except (OverflowError, ValueError, RecursionError):
        raise LoiBieuThuc(f'"{bt[:60]}": số quá lớn') from None
    if len(_DEM) > 5000:
        _DEM.clear()
    _DEM[bt] = f = _Ham(ma, bt, frozenset(ten))
    return f


def tinh(bt, bien=None):
    """Tính một lần."""
    return dich(bt)(bien or {})
