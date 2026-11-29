# -*- coding: utf-8 -*-
"""المحرك التكيفي لتطبيق Teach2Reach (سابعة أساسي - رياضيات).

1. محقق الأخطاء  : يفسّر الإجابة الخاطئة كفرضية تربوية (يبدو أنك ...) لا كحكم قاطع.
2. مولّد التحقق  : تمارين عشوائية متماثلة البنية مع التمرين الأصلي (Transfer).
3. الإتقان والتوصية: حالة مفسَّرة لكل محور، ثم أفضل نشاط تالٍ.

وحدة خالصة: لا Tkinter ولا SQLite. مكتبة بايثون القياسية فقط (ast, random, re).
قاعدة الكتابة نفسها كما في seed_data: العربية في كتل "t" و"h"، والعبارات
الرياضية في كتل "m" (من اليسار إلى اليمين). لذلك لا نضع عبارات رياضية داخل
رسائل عربية، بل أعدادا منفردة فقط.
"""

import ast
import random
import re

from seed_data import CHAPTERS

ORDINALS = {1: "التمرين الأول", 2: "التمرين الثاني", 3: "التمرين الثالث"}
LEVELS = {"none": "غير مكتسب", "learning": "في طور الاكتساب", "mastered": "مكتسب"}
GENERIC = "إجابة غير صحيحة. حاول مرة أخرى، ويمكنك الاستعانة بالتلميح."

# رمز الخطأ: (اسمه، نصيحة المراجعة). "other" = خطأ لم نتعرف عليه.
ERRORS = {
    "pow_mul": ("ضرب الأساس في الدليل",
                "راجع تعريف القوة: هي جداء عامل متكرر، وليست ضرب الأساس في الدليل."),
    "pow_add": ("جمع الأساس والدليل",
                "راجع تعريف القوة: الدليل يخبرنا كم مرة نكرر الأساس في الضرب."),
    "pow_swap": ("تبديل الأساس والدليل",
                 "ميّز بين الأساس، وهو العدد المكرر، والدليل، وهو عدد مرات التكرار."),
    "pow_one": ("قوة أساسها واحد",
                "راجع الحالة الخاصة: كل قوة أساسها واحد تساوي واحدا."),
    "pow10": ("عدد أصفار قوى العشرة",
              "راجع قوى العدد عشرة: الدليل يساوي عدد الأصفار على يمين الرقم واحد."),
    "order_ops": ("أولوية العمليات",
                  "راجع الترتيب: القوى أولا، ثم الضرب، ثم الجمع والطرح من اليسار إلى اليمين."),
    "sum_forgot": ("نسيان حد في الجمع",
                   "عُدّ الحدود قبل البدء، وتأكد في النهاية أنك استعملتها كلها."),
    "sum_double": ("استعمال حد مرتين",
                   "اشطب كل حد بعد استعماله حتى لا تحسبه مرتين."),
    "sum_carry": ("خطأ في الاحتفاظ عند الجمع",
                  "أعد حساب كل مجموع جزئي بهدوء، وانتبه إلى الاحتفاظ بين الخانات."),
    "peri_missing": ("نقص ضلع في المحيط",
                     "المحيط هو مجموع أطوال الأضلاع الثلاثة كلها، فتأكد أنك استعملتها جميعا."),
    "peri_area": ("الخلط بين المحيط والمساحة",
                  "المحيط هو مجموع أطوال الأضلاع، وليس جداء طولين."),
    "rel_swap": ("الخلط بين التوازي والتعامد",
                 "ارسم الوضعية بالكوس، ثم راجع خاصيتي التعامد والتوازي في الدرس."),
    "other": ("خطأ غير مصنّف", "أعد قراءة السؤال ببطء، واستعن بالتلميحات."),
}

MESSAGES = {
    "pow_mul": "يبدو أنك ضربت الأساس في الدليل. تذكّر أن القوة جداء عامل متكرر: "
               "الدليل يخبرك كم مرة تكرّر الأساس.",
    "pow_add": "يبدو أنك جمعت الأساس والدليل. تذكّر أن القوة جداء عامل متكرر: "
               "الدليل يخبرك كم مرة تكرّر الأساس.",
    "pow_swap": "يبدو أنك بدّلت بين الأساس والدليل. انظر أيّ العددين هو المكرر، "
                "وأيّهما يعدّ مرات التكرار.",
    "pow_one": "ربما لم تستعمل الحالة الخاصة جيدا: ماذا تساوي قوة أساسها واحد "
               "مهما كان دليلها؟",
    "pow10": "يبدو أنك أخطأت في عدد الأصفار عند حساب قوة العدد عشرة. "
             "الدليل يساوي عدد الأصفار على يمين الرقم واحد.",
    "order_ops": "يبدو أنك أنجزت العمليات من اليسار إلى اليمين دون احترام الأولوية. "
                 "تذكّر: القوى أولا، ثم الضرب، ثم الجمع والطرح.",
    "sum_forgot": "يبدو أنك نسيت أحد الحدود: إجابتك تشبه مجموع %d حدود فقط من أصل %d. "
                  "عُدّ الحدود ثم تأكد أنك استعملتها كلها.",
    "sum_double": "يبدو أنك استعملت أحد الحدود مرتين. اشطب كل حد بعد استعماله.",
    "sum_carry": "ربما أخطأت في الاحتفاظ بين خانتين عند أحد المجاميع الجزئية. "
                 "أعد حساب كل قوس على حدة.",
    "peri_missing": "يبدو أنك جمعت ضلعين فقط. للمثلث ثلاثة أضلاع، والضلع الثالث "
                    "تستنتجه من خاصية الموسط العمودي.",
    "peri_area": "يبدو أنك خلطت بين المحيط والمساحة. المحيط هو مجموع أطوال الأضلاع "
                 "الثلاثة، وليس جداء طولين.",
    "rel_parallel": "يبدو أنك اعتقدت أن المستقيمين عموديان على بعضهما. لكن مستقيمين "
                    "عموديين على نفس المستقيم لا يتقاطعان. ارسمهما بالكوس ولاحظ ذلك.",
    "rel_perp": "يبدو أنك اعتقدت أن النتيجة تبقى توازيا. لكن المستقيم العمودي على أحد "
                "مستقيمين متوازيين يقطع الآخر بزاوية قائمة. ارسم الوضعية بالكوس.",
}

# تمارين المحتوى الأصلي. المحاور 1 و3: العبارة تُقرأ من كتلة السؤال الرياضية.
SEED_META = {
    (1, 1): {"kind": "expr"}, (1, 2): {"kind": "expr"}, (1, 3): {"kind": "expr"},
    (2, 1): {"kind": "relation"}, (2, 2): {"kind": "relation"},
    (2, 3): {"kind": "perimeter", "a": 5, "b": 6},   # MA = MB = 5 و AB = 6
    (3, 1): {"kind": "expr"}, (3, 2): {"kind": "expr"}, (3, 3): {"kind": "expr"},
}


# ================================================================ العبارات
_SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹"
_OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b,
        ast.Mult: lambda a, b: a * b, ast.Pow: None}


def sup(number):
    return "".join(_SUP[int(d)] for d in str(number))


def to_python(text):
    """عبارة الدرس (⁵ و × و −) إلى صيغة بايثون قابلة للتحليل بـ ast."""
    text = text.replace("−", "-").replace("×", "*")
    return re.sub(r"(\d)([⁰¹²³⁴⁵⁶⁷⁸⁹]+)",
                  lambda m: m.group(1) + "**" + "".join(
                      str(_SUP.index(c)) for c in m.group(2)), text).strip()


def _ev(node, rule=None):
    """تقييم آمن (دون eval). rule: قاعدة قوة بديلة لمحاكاة سوء فهم."""
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_ev(node.operand, rule)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        a, b = _ev(node.left, rule), _ev(node.right, rule)
        if isinstance(node.op, ast.Pow):
            if not (0 <= b <= 30 and abs(a) <= 10 ** 6):
                raise ValueError("power out of range")
            return rule(a, b) if rule else a ** b
        return _OPS[type(node.op)](a, b)
    raise ValueError("unsupported expression")


def _swap(a, n):
    if a > 30:
        raise ValueError("power out of range")
    return n ** a


POW_RULES = {
    "pow_mul": lambda a, n: a * n,
    "pow_add": lambda a, n: a + n,
    "pow_swap": _swap,
    "pow_one": lambda a, n: n if a == 1 else a ** n,
    "pow10": lambda a, n: 10 ** (n + 1) if a == 10 else a ** n,
}


def _left_to_right(src):
    """القوى أولا ثم بقية العمليات من اليسار إلى اليمين. None إن وُجدت أقواس."""
    flat = src.replace(" ", "")
    tokens = re.findall(r"\d+(?:\*\*\d+)?|[-+*]", flat)
    if "".join(tokens) != flat or len(tokens) % 2 == 0:
        return None
    def operand(token):
        base, _, power = token.partition("**")
        return int(base) ** int(power) if power else int(base)
    total = operand(tokens[0])
    for op, token in zip(tokens[1::2], tokens[2::2]):
        value = operand(token)
        total = total + value if op == "+" else total - value if op == "-" else total * value
    return total


def _sum_terms(node):
    """حدود مجموع أعداد صحيحة فقط (دون قوى ولا طرح ولا ضرب)، وإلا None."""
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return [node.value]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _sum_terms(node.left), _sum_terms(node.right)
        return left + right if left is not None and right is not None else None
    return None


def _expr_of(exercise, meta):
    if meta.get("expr"):
        return meta["expr"]
    math = [text for kind, text in exercise.get("question", ()) if kind == "m"]
    if not math:
        raise ValueError("no expression")
    return math[-1]


# ================================================================ محقق الأخطاء
def _diagnose_expr(expr, value):
    src = to_python(expr)
    tree = ast.parse(src, mode="eval").body
    correct = _ev(tree)
    if any(isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow) for n in ast.walk(tree)):
        for code, rule in POW_RULES.items():
            try:
                if _ev(tree, rule) == value != correct:
                    return code, MESSAGES[code]
            except ValueError:
                continue
    if _left_to_right(src) == value != correct:
        return "order_ops", MESSAGES["order_ops"]
    terms = _sum_terms(tree)
    if terms and len(terms) > 2:
        total = sum(terms)
        if any(total - t == value for t in terms):
            return "sum_forgot", MESSAGES["sum_forgot"] % (len(terms) - 1, len(terms))
        if any(total + t == value for t in terms):
            return "sum_double", MESSAGES["sum_double"]
    if terms and abs(value - correct) in (10, 100, 1000):
        return "sum_carry", MESSAGES["sum_carry"]
    return None


def _structure_feedback(expr):
    """ملاحظة بنيوية على عبارة لم نتعرف على خطئها فيها."""
    tree = ast.parse(to_python(expr), mode="eval").body
    nodes = [n for n in ast.walk(tree) if isinstance(n, ast.BinOp)]
    powers = sum(isinstance(n.op, ast.Pow) for n in nodes)
    mixed = any(isinstance(n.op, ast.Mult) for n in nodes) and \
        any(isinstance(n.op, (ast.Add, ast.Sub)) for n in nodes)
    terms = _sum_terms(tree)
    parts = ["لا أستطيع تحديد سبب الخطأ بدقة، لكن بنية العبارة تقترح ما يلي."]
    if powers:
        parts.append("في العبارة %d قوى: احسب كل قوة على حدة قبل أي عملية أخرى." % powers)
    if mixed:
        parts.append("ثم أنجز الضرب قبل الجمع والطرح.")
    if terms:
        parts.append("في العبارة %d حدود: ابحث عن حدّين مجموعهما عدد سهل، "
                     "واستعمل أرقام الآحاد." % len(terms))
    parts.append("أعد الحساب خطوة خطوة ودوّن نتيجة كل خطوة.")
    return " ".join(parts)


def _diagnose_perimeter(meta, value):
    a, b = meta["a"], meta["b"]
    if value in (a + b, 2 * a):
        return "peri_missing", MESSAGES["peri_missing"]
    if value == a * b or (a * b % 2 == 0 and value == a * b // 2):
        return "peri_area", MESSAGES["peri_area"]
    return None


def _diagnose_relation(exercise, value):
    if value != exercise.get("answer"):
        key = "rel_parallel" if exercise.get("answer") == "parallel" else "rel_perp"
        return "rel_swap", MESSAGES[key]
    return None


def _meta(exercise):
    meta = exercise.get("meta") or SEED_META.get(
        (exercise.get("chapter_id"), exercise.get("number")))
    if meta:
        return meta
    return {"kind": "expr"} if exercise.get("answer_type") == "number" else {}


def diagnose(exercise, value):
    """يفسّر إجابة خاطئة. يعيد (رمز الخطأ، رسالة عربية بصيغة الاحتمال).

    الترتيب: كشف نمط محدد، ثم الرسالة المكتوبة في المحتوى، ثم ملاحظة بنيوية.
    """
    meta, kind, expr = _meta(exercise), _meta(exercise).get("kind"), None
    try:
        found = None
        if kind == "expr":
            expr = _expr_of(exercise, meta)
            found = _diagnose_expr(expr, value)
        elif kind == "perimeter":
            found = _diagnose_perimeter(meta, value)
        elif kind == "relation":
            found = _diagnose_relation(exercise, value)
        if found:
            return found
        authored = exercise.get("mistakes", {}).get(str(value))
        if authored:
            return "other", authored
        if expr is not None:
            return "other", _structure_feedback(expr)
    except (ValueError, SyntaxError, KeyError, TypeError):
        pass
    return "other", exercise.get("mistakes", {}).get(str(value), GENERIC)


def pick_focus(error_code, already):
    """رمز الخطأ الذي يُخصَّص له التلميح القادم، أو '' إن لم يلزم."""
    if error_code in ERRORS and error_code != "other" and error_code not in already:
        return error_code
    return ""


def hint_blocks(exercise, index, focus=""):
    """كتل التلميح رقم index، مسبوقة بتنبيه يخص خطأ التلميذ السابق إن وُجد."""
    blocks = list(exercise["hints"][index])
    if focus in ERRORS:
        blocks.insert(0, ("t", "تنبيه حسب محاولتك السابقة: " + ERRORS[focus][1]))
    return blocks


# ================================================================ مولّد التحقق
def _sig(blocks):
    return "|".join(text for kind, text in blocks if kind == "m")


def _pair(rng, total, low):
    """عددان مجموعهما total ورقما آحادهما يكمّل أحدهما الآخر إلى عشرة."""
    while True:
        x = rng.randint(low, total - low)
        if x % 10:
            return x, total - x


def _power_lines(a, n):
    steps = [" × ".join([str(a)] * n)]
    steps += [" × ".join([str(a ** k)] + [str(a)] * (n - k)) for k in range(2, n)]
    head = "%d%s" % (a, sup(n))
    return "%s = %s" % (head, " = ".join(steps)), "%s = %d" % (head, a ** n)


def _gen_power(rng):
    while True:
        a, n = rng.randint(2, 9), rng.randint(2, 5)
        value = a ** n
        if value <= 1500 and len({value, a * n, a + n, n ** a}) == 4:
            break
    expansion, result = _power_lines(a, n)
    head = "%d%s" % (a, sup(n))
    return {
        "question": [("t", "أحسب القوة التالية:"), ("m", head)],
        "answer": str(value), "meta": {"kind": "expr", "expr": head},
        "hints": [
            [("t", "حدّد الأساس والدليل: أيّ عدد سنكرره؟ وكم مرة؟")],
            [("t", "اكتب القوة في صورة جداء عوامل متساوية، عدد عواملها يساوي الدليل:"),
             ("m", "%s = %s" % (head, " × ".join([str(a)] * n)))],
            [("t", "احسب الجداء خطوة خطوة، وابدأ بأول عاملين:"),
             ("m", "%d × %d = %d" % (a, a, a * a))],
        ],
        "correction": [
            ("t", "الأساس والدليل معروفان، إذن نكرر الأساس بعدد مرات الدليل:"),
            ("m", expansion), ("m", result)],
    }


def _gen_power_sum(rng):
    a, n = rng.randint(2, 9), rng.randint(2, 3)
    one, ten = rng.randint(2, 9), rng.randint(2, 4)
    terms = [(a, n), (1, one), (10, ten)]
    rng.shuffle(terms)
    values = [b ** e for b, e in terms]
    expr = " + ".join("%d%s" % (b, sup(e)) for b, e in terms)
    lines = []
    for base, exp in terms:
        head = "%d%s" % (base, sup(exp))
        if base in (1, 10):
            lines.append(("m", "%s = %d" % (head, base ** exp)))
        else:
            lines.append(("m", "%s = %s = %d" % (
                head, " × ".join([str(base)] * exp), base ** exp)))
    first = "%d%s = %s = %d" % (a, sup(n), " × ".join([str(a)] * n), a ** n)
    return {
        "question": [("t", "أحسب العبارة التالية:"), ("m", expr)],
        "answer": str(sum(values)), "meta": {"kind": "expr", "expr": expr},
        "hints": [
            [("t", "احسب كل قوة على حدة قبل أن تجمع.")],
            [("t", "تذكّر الحالتين الخاصتين: قوة أساسها واحد، وقوى العدد عشرة.")],
            [("t", "ابدأ بالقوة العادية، ثم أكمل القوتين الباقيتين بنفسك:"), ("m", first)],
        ],
        "correction": [("t", "نحسب كل قوة على حدة:")] + lines + [
            ("t", "ثم نجمع النتائج:"),
            ("m", "%s = %d" % (" + ".join(map(str, values)), sum(values)))],
    }


def _gen_precedence(rng):
    while True:
        a, n = rng.randint(2, 6), rng.randint(2, 3)
        b, c, k = rng.randint(2, 4), rng.randint(2, 5), rng.randint(2, 3)
        big, small = a ** n, b ** 2
        if big > small * c and (big - small) * c != big - small * c:
            break
    ten = 10 ** k
    result = big - small * c + ten
    expr = "%d%s − %d%s × %d + 10%s" % (a, sup(n), b, sup(2), c, sup(k))
    return {
        "question": [("t", "أحسب العبارة التالية مع احترام أولوية العمليات:"), ("m", expr)],
        "answer": str(result), "meta": {"kind": "expr", "expr": expr},
        "hints": [
            [("t", "الترتيب: القوى أولا، ثم الضرب، ثم الطرح والجمع من اليسار إلى اليمين.")],
            [("t", "احسب القوى الثلاث وعوّض كل واحدة بقيمتها في العبارة.")],
            [("t", "بعد حساب القوى تصبح العبارة كما يلي. أيّ عملية تنجزها الآن؟"),
             ("m", "%d − %d × %d + %d" % (big, small, c, ten))],
        ],
        "correction": [
            ("t", "أولا: نحسب القوى."), ("m", "%d − %d × %d + %d" % (big, small, c, ten)),
            ("t", "ثانيا: ننجز الضرب."), ("m", "%d − %d + %d" % (big, small * c, ten)),
            ("t", "ثالثا: ننجز الطرح ثم الجمع من اليسار إلى اليمين."),
            ("m", "%d + %d = %d" % (big - small * c, ten, result))],
    }


_LINES = ["D", "L", "K", "T", "R", "S", "F", "G", "Δ"]


def _gen_relation(rng, prop):
    x, y, z = ("(%s)" % name for name in rng.sample(_LINES, 3))
    if prop == 1:       # عموديان على نفس المستقيم => متوازيان
        given, asked, answer = ["%s ⊥ %s" % (x, z), "%s ⊥ %s" % (y, z)], (x, y), "parallel"
        hints = [("t", "ارسم المستقيم المشترك، ثم ارسم بالكوس مستقيمين عموديين عليه في نقطتين مختلفتين."),
                 ("t", "لاحظ رسمك: هل يلتقي المستقيمان إذا مددتهما؟ وهل يكوّنان زاوية قائمة؟"),
                 ("t", "ابحث في ملخص الدرس عن الخاصية التي تتحدث عن مستقيمين عموديين على نفس المستقيم.")]
        correction = [("t", "المستقيمان عموديان على نفس المستقيم."),
                      ("t", "حسب الخاصية الأولى: المستقيمان العموديان على نفس المستقيم متوازيان."),
                      ("m", "%s ∥ %s" % asked), ("t", "الجواب: متوازيان.")]
    else:               # متوازيان وعمودي على أحدهما => عمودي على الآخر
        perp_to, other = rng.sample([x, y], 2)
        given = ["%s ∥ %s" % (x, y), "%s ⊥ %s" % (z, perp_to)]
        asked, answer = (z, other), "perpendicular"
        hints = [("t", "ارسم مستقيمين متوازيين، ثم ارسم بالكوس مستقيما عموديا على أحدهما."),
                 ("t", "مدّد المستقيم الذي رسمته حتى يقطع المستقيم الآخر، ثم قِس الزاوية بينهما."),
                 ("t", "ابحث في ملخص الدرس عن الخاصية التي تنطلق من مستقيمين متوازيين.")]
        correction = [("t", "هناك مستقيمان متوازيان، والمستقيم الثالث عمودي على أحدهما."),
                      ("t", "حسب الخاصية الثانية: كل مستقيم عمودي على أحد مستقيمين متوازيين يكون عموديا على الآخر."),
                      ("m", "%s ⊥ %s" % asked), ("t", "الجواب: متعامدان.")]
    rng.shuffle(given)
    return {
        "question": [("t", "نعتبر المعطيات التالية:")] + [("m", g) for g in given] + [
            ("t", "ما هي الوضعية النسبية للمستقيمين التاليين؟ أجب بكلمة واحدة: متوازيان أو متعامدان."),
            ("m", "%s , %s" % asked)],
        "answer": answer, "meta": {"kind": "relation"},
        "hints": [[h] for h in hints], "correction": correction,
    }


_TRIANGLES = [("M", "A", "B"), ("N", "C", "D"), ("K", "E", "F"), ("S", "P", "Q"), ("T", "R", "U")]


def _gen_perimeter(rng):
    m, p, q = rng.choice(_TRIANGLES)
    while True:
        a = rng.randint(3, 12)
        b = rng.randint(2, 2 * a - 1)
        if b != a and a * b != 2 * a + b and a * b != 2 * (2 * a + b):
            break
    given, other = rng.sample([m + p, m + q], 2)
    perimeter = 2 * a + b
    return {
        "question": [
            ("t", "نعتبر قطعة مستقيم وموسطها العمودي، ونقطة من هذا الموسط لا تنتمي إلى القطعة. المعطيات:"),
            ("m", "%s ∈ (Δ)" % m), ("m", "%s = %d cm" % (given, a)),
            ("m", "%s%s = %d cm" % (p, q, b)),
            ("t", "أحسب محيط المثلث التالي بالصنتيمتر:"), ("m", m + p + q)],
        "answer": str(perimeter), "meta": {"kind": "perimeter", "a": a, "b": b},
        "hints": [
            [("t", "المحيط هو مجموع أطوال الأضلاع الثلاثة. أيّ ضلع ينقصنا طوله؟")],
            [("t", "النقطة تنتمي إلى الموسط العمودي. ماذا تعرف عن بعدها عن طرفي القطعة؟")],
            [("t", "استنتج طول الضلع الناقص من هذه المساواة، ثم اجمع الأطوال الثلاثة:"),
             ("m", "%s = %s" % (other, given))],
        ],
        "correction": [
            ("t", "النقطة تنتمي إلى الموسط العمودي للقطعة، إذن هي متساوية البعد عن طرفيها:"),
            ("m", "%s = %s = %d cm" % (other, given, a)),
            ("t", "المحيط هو مجموع أطوال الأضلاع الثلاثة:"),
            ("m", "%s + %s + %s%s = %d + %d + %d = %d cm" % (
                m + p, m + q, p, q, a, a, b, perimeter))],
    }


def _sum_exercise(terms, groups, rest, hint_note):
    """تمرين جمع ذكي: groups أزواج مجموعها عدد سهل، rest حدود تبقى وحدها."""
    total = sum(terms)
    grouped = " + ".join("(%d + %d)" % g for g in groups) + "".join(" + %d" % r for r in rest)
    sums = [a + b for a, b in groups] + list(rest)
    unit = groups[0][0] % 10
    return {
        "question": [("t", "أحسب بأيسر طريقة:"), ("m", " + ".join(map(str, terms)))],
        "answer": str(total),
        "meta": {"kind": "expr", "expr": " + ".join(map(str, terms))},
        "hints": [
            [("t", hint_note)],
            [("t", "استعن بأرقام الآحاد: كل زوج يكمّل رقما آحاده بعضهما بعضا إلى عشرة، مثل:"),
             ("m", "%d + %d = 10" % (unit, 10 - unit))],
            [("t", "جمّع الحدود هكذا، ثم احسب كل قوس" +
              (" وأضف الحد الباقي:" if rest else ":")), ("m", grouped)],
        ],
        "correction": [
            ("t", "نبدّل ترتيب الحدود ثم نجمّعها بذكاء:"), ("m", grouped),
            ("m", "= %s = %d" % (" + ".join(map(str, sums)), total))],
    }


def _gen_sum3(rng):
    s = rng.choice([100, 200])
    x, y = _pair(rng, s, 11)
    z = rng.randint(11, 99)
    first, second = rng.sample([x, y], 2)
    return _sum_exercise([first, z, second], [(x, y)], [z],
                         "انظر إلى أرقام الآحاد: أيّ رقمين مجموعهما عشرة؟")


def _gen_sum4(rng):
    (a1, b1), (a2, b2) = _pair(rng, rng.choice([100, 200, 300]), 11), _pair(rng, rng.choice([100, 200]), 11)
    return _sum_exercise([a1, a2, b1, b2], [(a1, b1), (a2, b2)], [],
                         "ابحث عن زوجين من الحدود، مجموع كل زوج منهما عدد سهل.")


def _gen_sum5(rng):
    (a1, b1), (a2, b2) = _pair(rng, rng.choice([500, 1000]), 101), _pair(rng, rng.choice([300, 400, 500, 600]), 101)
    r = rng.randint(21, 99)
    return _sum_exercise([a1, a2, r, b1, b2], [(a1, b1), (a2, b2)], [r],
                         "توجد خمسة حدود: ابحث عن زوجين مناسبين، وسيبقى حد واحد وحده.")


GENERATORS = {
    (1, 1): _gen_power, (1, 2): _gen_power_sum, (1, 3): _gen_precedence,
    (2, 1): lambda rng: _gen_relation(rng, 1), (2, 2): lambda rng: _gen_relation(rng, 2),
    (2, 3): _gen_perimeter,
    (3, 1): _gen_sum3, (3, 2): _gen_sum4, (3, 3): _gen_sum5,
}


def generate_transfer(chapter_id, number, rng=None, avoid=()):
    """تمرين تحقق جديد على مهارة التمرين (chapter_id, number).

    يحمل نفس مفاتيح تمرين قاعدة البيانات (question, answer_type, answer, mistakes,
    hints, correction) فيعمل مع نفس واجهة التحقق. 'sig' يمنع تكرار السؤال نفسه.
    """
    generator = GENERATORS.get((chapter_id, number))
    if generator is None:
        raise LookupError("no transfer generator for %r/%r" % (chapter_id, number))
    rng = rng or random.Random()
    seed = CHAPTERS[chapter_id - 1]["exercises"][number - 1]["question"]
    seen = set(avoid) | {_sig(seed)}
    for _ in range(50):
        exercise = generator(rng)
        if _sig(exercise["question"]) not in seen:
            break
    exercise.update(chapter_id=chapter_id, number=number, answer_type=(
        "relation" if exercise["meta"]["kind"] == "relation" else "number"),
        mistakes={}, transfer=True, sig=_sig(exercise["question"]))
    return exercise


# ================================================================ الإتقان والتوصية
def chapter_mastery(stats):
    """حالة محور مع أسبابها. stats: ناتج Database.chapter_stats.

    - غير مكتسب  : لم يُحلّ أي تمرين بعد.
    - مكتسب      : كل التمارين محلولة، ونجاح في تمرين تحقق واحد على الأقل
                   من كل تمرينين بجهد خفيف (تلميحات ومحاولات قليلة)،
                   أو في كل تمارين التحقق مهما كان الجهد.
    - في طور الاكتساب: ما بين ذلك.
    """
    total = max(stats["total"], 1)
    solved, transfer = stats["solved"], stats["transfer"]
    attempts, hints = stats["attempts"], stats["hints"]
    need = min(2, total)
    light = hints <= total and attempts <= 2 * total
    target = need if light else total
    if solved == 0:
        level = "none"
    elif solved == total and transfer >= target:
        level = "mastered"
    else:
        level = "learning"
    reasons = ["التمارين المحلولة: %d من %d." % (solved, total),
               "تمارين التحقق الناجحة: %d من %d." % (transfer, total)]
    if solved:
        reasons.append("عدد المحاولات قبل النجاح: %d، وعدد التلميحات المستعملة: %d."
                       % (attempts, hints))
    if level == "none":
        reasons.append("لم تنجح بعد في أي تمرين من هذا المحور، فلنبدأ بالتعريف ثم التمرين الأول.")
    elif level == "learning":
        if solved < total:
            reasons.append("يبقى %d تمارين لم تحلها بعد." % (total - solved))
        if transfer < target:
            reasons.append("لتصبح مكتسبا، انجح في %d تمارين تحقق على الأقل." % target)
        if not light:
            reasons.append("استعملت تلميحات ومحاولات كثيرة، فنحتاج دليلا أقوى بنجاحك في كل تمارين التحقق.")
    else:
        reasons.append("حللت كل التمارين ونجحت في تمارين جديدة على نفس المهارة: فهمك حقيقي.")
    return {"level": level, "label": LEVELS[level], "reasons": reasons}


def recurring_mistakes(stats):
    """أخطاء تستحق تنبيها: نفس النمط في تمرينين، أو تمرين لم يُحلّ بعد محاولتين."""
    found = {}
    for row in stats["rows"]:
        code = row["last_error_type"]
        if code in ERRORS and code != "other":
            found.setdefault(code, []).append(row)
    alerts = []
    for code, rows in found.items():
        if len(rows) >= 2 or any(not r["solved"] and r["attempts"] >= 2 for r in rows):
            alerts.append({"type": code, "label": ERRORS[code][0],
                           "advice": ERRORS[code][1], "count": len(rows)})
    return alerts


def _next_activity(stats, title):
    rows = stats["rows"]
    for row in rows:
        if not row["solved"] and row["last_error_type"]:
            label = ERRORS.get(row["last_error_type"], ERRORS["other"])[0]
            return "exercise", row["exercise_num"], (
                "نقترح عليك حل %s من «%s»، فقد ظهرت فيه ملاحظة تحتاج إلى مراجعة: %s."
                % (ORDINALS[row["exercise_num"]], title, label))
    for row in rows:
        if not row["solved"]:
            ordinal = ORDINALS[row["exercise_num"]]
            if row["attempts"]:
                text = "نقترح عليك حل %s من «%s»، لأنك لم تنجح فيه بعد." % (ordinal, title)
            else:
                text = "نقترح أن تواصل بحل %s من «%s»، فهو الخطوة التالية في هذا المحور." % (
                    ordinal, title)
            return "exercise", row["exercise_num"], text
    for row in rows:
        if not row["transfer_solved"]:
            return "transfer", row["exercise_num"], (
                "نقترح عليك تمرين تحقق على مهارة %s من «%s»، لتتأكد أنك تفهم الدرس حقا "
                "وليس التمرين الأصلي فقط." % (ORDINALS[row["exercise_num"]], title))
    return None


def recommend(all_stats, titles):
    """أفضل نشاط تالٍ: نعالج الخطأ الظاهر، ثم نكمل ما بدأناه، ثم نبدأ محورا جديدا.

    يعيد {action: exercise|transfer|done, chapter_id, number, text}.
    """
    ranked = []
    for stats in all_stats:
        level = chapter_mastery(stats)["level"]
        if level == "mastered":
            continue
        active = any(not r["solved"] and r["last_error_type"] for r in stats["rows"])
        ranked.append((0 if active else 1 if level == "learning" else 2,
                       stats["chapter_id"], stats))
    for _, chapter_id, stats in sorted(ranked, key=lambda item: item[:2]):
        step = _next_activity(stats, titles.get(chapter_id, ""))
        if step:
            action, number, text = step
            return {"action": action, "chapter_id": chapter_id, "number": number, "text": text}
    return {"action": "done", "chapter_id": None, "number": None,
            "text": "ممتاز! أتقنت كل المحاور. يمكنك مراجعة أي درس أو إعادة التمارين متى شئت."}
