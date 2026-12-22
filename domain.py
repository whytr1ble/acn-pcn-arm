"""Сопоставление готовых индексов исторической системы ACN–PCN."""
import re
from decimal import Decimal

PASS = "Критерии учебной проверки выполнены"
FAIL = "Критерий не выполнен, нужна оценка специалиста"
UNKNOWN = "Недостаточно данных"
LIMITS = {"W": None, "X": Decimal("1.75"), "Y": Decimal("1.25"),
          "Z": Decimal("0.50")}
KG = {"кг": Decimal(1), "lb": Decimal("0.45359237")}
MPA = {"МПа": Decimal(1), "кПа": Decimal("0.001"),
       "psi": Decimal("0.006894757293168")}
PCN = re.compile(r"([0-9]{1,6})/([FR])/([ABCD])/([WXYZ])/([TU])")


def number(value, field):
    """Положительное десятичное число, без показателя степени."""
    raw = str(value).strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,10})?", raw) or Decimal(raw) <= 0:
        raise ValueError(f"{field} — введите положительное число "
                         "(до 8 цифр целой и 10 дробной части).")
    return Decimal(raw)


def decimal_text(value):
    return format(value.normalize(), "f")


def fmt(value, digits=None):
    if value is None or value == "":
        return "—"
    value = Decimal(value)
    s = decimal_text(value) if digits is None else format(value, f".{digits}f")
    return s.replace(".", ",")


def parse_pcn(code):
    match = PCN.fullmatch(str(code).strip().upper())
    if not match or int(match[1]) <= 0:
        raise ValueError("Неверный PCN. Формат: число/F или R/A–D/W–Z/T или U. "
                         "Пример: 59/F/B/X/U. Используйте латиницу.")
    return match.groups()


def convert(value, unit, factors, field):
    if unit not in factors:
        raise ValueError(f"{field} — неизвестная единица измерения.")
    # Максимальная длина мантиссы при умножении не превышает 31 цифры.
    from decimal import localcontext
    with localcontext() as ctx:
        ctx.prec = 40
        return number(value, field) * factors[unit]


def evaluate(code, aircraft_id, mass, unit, rows):
    """Вернуть протокол для точного совпадения. Округление только при выводе."""
    result = dict(status=UNKNOWN, reason="", row=None, delta=None,
                  acn_ok=None, pressure_ok=None, mpa=None, limit=None,
                  kg=None, pcn_number=None, pressure_class=None)
    trace = result["trace"] = []
    step = "R1"
    try:
        pcn, surface, base, category, _ = parse_pcn(code)
        limit = LIMITS[category]
        result.update(pcn_number=pcn, pressure_class=category,
                      limit=str(limit) if limit is not None else None)
        kg = convert(mass, unit, KG, "Масса")
        result["kg"] = decimal_text(kg)
        trace.append(f"R1   Код {code} принят, масса {fmt(kg)} кг.")
        step = "R2"
        candidates = [r for r in rows if r["aircraft_id"] == aircraft_id]
        if not candidates:
            raise ValueError("Нет таблицы ACN для выбранной конфигурации ВС.")
        same_mass = [r for r in candidates
                     if convert(r["mass"], r["mass_unit"], KG, "Масса") == kg]
        if not same_mass:
            raise ValueError("Нет такой табличной массы. Интерполяция отключена.")
        matched = [r for r in same_mass
                   if r["surface"] == surface and r["base"] == base]
        if not matched:
            raise ValueError(f"Нет строки ACN для {surface}/{base} при заданной массе.")
        if len(matched) > 1:
            raise ValueError("Неоднозначный выбор строки ACN. Проверьте справочник.")
        row = dict(matched[0])
        result["row"] = row
        if not row.get("url") or not row.get("note"):
            raise ValueError("Нет ссылки или примечания к источнику ACN.")
        acn = number(row["acn"], "ACN")
        trace.append(f"R2   Для {surface}/{base} найдена одна строка с источником.")
        step = "R3"
        delta = Decimal(pcn) - acn
        result.update(delta=decimal_text(delta), acn_ok=delta >= 0)
        sign = "≤" if result["acn_ok"] else ">"
        trace.append(f"R3   ACN {fmt(acn)} {sign} PCN {pcn}, разность {fmt(delta)}.")
        step = "R4"
        if row.get("pressure") not in (None, ""):
            mpa = convert(row["pressure"], row["pressure_unit"], MPA, "Давление")
            result["mpa"] = format(mpa, "f")
        elif limit is not None:
            raise ValueError(f"Для категории {category} требуется давление в шинах.")
        if limit is not None:
            result["pressure_ok"] = mpa <= limit
            sign = "≤" if result["pressure_ok"] else ">"
            trace.append(f"R4   {category} · {fmt(mpa)} {sign} {fmt(limit)} МПа.")
        else:
            trace.append("R4   W · Ограничения по давлению нет.")
        errors = []
        if not result["acn_ok"]:
            errors.append("ACN превышает PCN.")
        if result["pressure_ok"] is False:
            errors.append("Давление выше предела.")
        result["status"] = FAIL if errors else PASS
        result["reason"] = " ".join(errors) or (
            "ACN не превышает PCN. Для W давление не ограничено."
            if limit is None else "ACN и давление не превышают заданных пределов.")
    except ValueError as exc:
        result["reason"] = str(exc)
        trace.append(f"{step}   {exc}")
    trace.append("R5   " + result["status"] + ".")
    return result
