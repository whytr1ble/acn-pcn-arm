"""Прикладные операции. Клиент передаёт идентификаторы, а не права или вывод."""
import csv
import hashlib
import hmac
import json
import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from domain import KG, MPA, convert, decimal_text, evaluate, number, parse_pcn

ROOT = Path(__file__).resolve().parent
DATABASE = ROOT / "data" / "arm.sqlite3"
URL = "https://www.faa.gov/documentlibrary/media/advisory_circular/150-5335-5c.pdf#page=52"
NOTE = "FAA AC 150/5335-5C, прил. C, табл. C-1, с. C-4"
ROLES = {"admin": "Администратор", "expert": "Специалист", "viewer": "Наблюдатель"}
KINDS = ("ВПП", "Рулёжная дорожка", "Перрон")
COLUMNS = {
    "sections": ("name", "kind", "pcn", "url", "note"),
    "aircraft": ("model", "config"),
    "acn_rows": ("aircraft_id", "mass", "mass_unit", "surface", "base",
                 "acn", "pressure", "pressure_unit", "url", "note")
}


def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600000)


def credentials(password):
    if not 8 <= len(password) <= 128:
        raise ValueError("Нужно от 8 до 128 символов пароля.")
    salt = os.urandom(16)
    return salt, digest(password, salt)


def csv_text(value):
    """Текстовые ячейки из справочников не должны запускать формулы."""
    if value is None:
        return ""
    text = str(value).replace(".", ",") if isinstance(value, float) else str(value)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def flag(value):
    if value is None:
        return "—"
    return "Да" if value else "Нет"


class Service:
    def __init__(self, path=DATABASE):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.row_factory = sqlite3.Row
        self._db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
        self.logout()
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            if not self._db.execute("SELECT id FROM users LIMIT 1").fetchone():
                self._seed()

    def _seed(self):
        for role in ROLES:
            self._db.execute(
                "INSERT INTO users(login,salt,password_hash,role,active) VALUES(?,?,?,?,1)",
                (role, *credentials(role.capitalize() + "2026"), role))
        self._db.execute(
            "INSERT INTO sections(name,kind,pcn,url,note) VALUES(?,?,?,?,?)",
            ("Учебная ВПП", "ВПП", "59/F/B/X/U", URL, NOTE + ". Условная ВПП."))
        for model, weight, share, pressure, values in [
            ("B737-300", "140000", "46,80", "201", ("33.1", "34.8", "38.7", "42.9")),
            ("B737-800", "174700", "47,04", "204", ("43.6", "45.8", "50.1", "54.9")),
            ("B747-400", "800000", "23,11", "200", ("53.7", "59.3", "71.0", "92.3"))
        ]:
            key = self._db.execute(
                "INSERT INTO aircraft(model,config) VALUES(?,?)",
                (model, share + " % массы на одну основную опору")).lastrowid
            for base, acn in zip("ABCD", values):
                self._db.execute(
                    "INSERT INTO acn_rows(aircraft_id,mass,mass_unit,surface,base,"
                    "acn,pressure,pressure_unit,url,note) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (key, weight, "lb", "F", base, acn, pressure, "psi", URL, NOTE))

    def logout(self):
        self._uid = None
        self._pending = None

    def close(self):
        self.logout()
        self._db.close()

    def login(self, login, password):
        self.logout()
        user = self._db.execute("SELECT * FROM users WHERE login=? AND active=1",
                                (login.strip(),)).fetchone()
        if not user or not hmac.compare_digest(
                user["password_hash"], digest(password, user["salt"])):
            raise ValueError("Проверьте логин, пароль и статус учётной записи.")
        self._uid = user["id"]
        return self._require(*ROLES)

    def _require(self, *roles):
        row = self._db.execute(
            "SELECT id,login,role FROM users WHERE id=? AND active=1",
            (self._uid,)).fetchone()
        if not row or row["role"] not in roles:
            raise PermissionError("Недостаточно прав. Проверьте свою учётную запись.")
        return dict(row)

    def users(self):
        self._require("admin")
        return [dict(r) for r in self._db.execute(
            "SELECT id,login,role,active FROM users ORDER BY id")]

    def set_user(self, login, role, active, password="", key=None):
        with self._db:
            self._require("admin")
            if key == self._uid:
                raise ValueError("Для изменения своей записи войдите под другим администратором.")
            login = login.strip()
            if not re.fullmatch(r"[a-zA-Z0-9._-]{3,32}", login):
                raise ValueError("Логин: 3–32 символа латиницы, цифры, точка, дефис или _.")
            if role not in ROLES or active not in (0, 1):
                raise ValueError("Недопустимая роль или статус.")
            if key is None:
                self._db.execute(
                    "INSERT INTO users(login,salt,password_hash,role,active) VALUES(?,?,?,?,?)",
                    (login, *credentials(password), role, active))
            else:
                changed = self._db.execute(
                    "UPDATE users SET login=?,role=?,active=? WHERE id=?",
                    (login, role, active, key))
                if not changed.rowcount:
                    raise ValueError("Пользователь не найден.")
                if password:
                    self._db.execute("UPDATE users SET salt=?,password_hash=? WHERE id=?",
                                     (*credentials(password), key))

    def catalog(self, table):
        self._require("expert")
        if table not in COLUMNS:
            raise ValueError("Неизвестный справочник.")
        # Только имена таблиц и полей из закрытого перечня. Значения через ?.
        return [dict(r) for r in self._db.execute(f"SELECT * FROM {table} ORDER BY id")]

    def put(self, table, data, key=None):
        with self._db:
            self._require("expert")
            if table not in COLUMNS:
                raise ValueError("Неизвестный справочник.")
            fields = COLUMNS[table]
            item = {k: str(data.get(k) if data.get(k) is not None else "").strip()
                    for k in fields}
            if any(not v for k, v in item.items() if k != "pressure"):
                raise ValueError("Заполните все обязательные поля.")
            if "url" in item:
                link = urlparse(item["url"])
                if link.scheme not in ("https", "http") or not link.hostname:
                    raise ValueError("Укажите ссылку на источник с https:// или http://.")
            if table == "sections":
                item["pcn"] = "/".join(parse_pcn(item["pcn"]))
                if item["kind"] not in KINDS:
                    raise ValueError("Проверьте тип участка.")
            elif table == "acn_rows":
                self._validate_row(item, key)
            if key is None:
                sql = f"INSERT INTO {table} ({','.join(fields)}) VALUES(" + (
                    ",".join("?" for _ in fields) + ")")
                return self._db.execute(sql, tuple(item.values())).lastrowid
            sets = ",".join(f"{field}=?" for field in fields)
            changed = self._db.execute(f"UPDATE {table} SET {sets} WHERE id=?",
                                       (*item.values(), key))
            if not changed.rowcount:
                raise ValueError("Запись не найдена.")
            return key

    def _validate_row(self, item, key):
        item["aircraft_id"] = int(item["aircraft_id"])
        if item["surface"] not in ("F", "R") or item["base"] not in tuple("ABCD"):
            raise ValueError("Проверьте покрытие и категорию основания.")
        item["acn"] = decimal_text(number(item["acn"], "ACN"))
        kg = convert(item["mass"], item["mass_unit"], KG, "Масса")
        item["mass"] = decimal_text(number(item["mass"], "Масса"))
        if item["pressure"]:
            convert(item["pressure"], item["pressure_unit"], MPA, "Давление")
            item["pressure"] = decimal_text(number(item["pressure"], "Давление"))
        else:
            item["pressure"] = None
        for row in self.catalog("acn_rows"):
            if row["id"] != key and all(row[k] == item[k] for k in
                                       ("aircraft_id", "surface", "base")):
                if convert(row["mass"], row["mass_unit"], KG, "Масса") == kg:
                    raise ValueError("Строка для этой массы и пары покрытия уже есть.")

    def preview(self, section_id, aircraft_id, mass, unit):
        self._pending = None
        user = self._require("expert")
        section = self._db.execute("SELECT * FROM sections WHERE id=?", (section_id,)).fetchone()
        plane = self._db.execute("SELECT * FROM aircraft WHERE id=?", (aircraft_id,)).fetchone()
        if not section or not plane:
            raise ValueError("Укажите участок и воздушное судно.")
        result = evaluate(section["pcn"], aircraft_id, mass, unit, self.catalog("acn_rows"))
        result.update(author=user["login"], section=dict(section), aircraft=dict(plane),
                      mass=str(mass).strip(), unit=unit)
        # Клиент не может поменять итог, отредактировав возвращённый словарь.
        self._pending = json.dumps(result, ensure_ascii=False)
        return result

    def save(self):
        with self._db:
            user = self._require("expert")
            if self._pending is None:
                raise ValueError("Сначала выполните проверку.")
            result = json.loads(self._pending)
            if user["login"] != result["author"]:
                raise ValueError("Сменился логин. Повторите проверку.")
            stamp = datetime.now().astimezone().isoformat(timespec="seconds")
            key = self._db.execute(
                "INSERT INTO checks(created_at,user_id,section_id,acn_id,snapshot) "
                "VALUES(?,?,?,?,?)", (stamp, user["id"], result["section"]["id"],
                                      (result["row"] or {}).get("id"), self._pending)).lastrowid
        self._pending = None
        return key

    def history(self):
        self._require("expert", "viewer")
        return [dict(json.loads(r["snapshot"]), id=r["id"], created_at=r["created_at"])
                for r in self._db.execute(
                    "SELECT id,created_at,snapshot FROM checks ORDER BY id DESC")]

    def export(self, filename):
        self._require("expert")
        records = self.history()
        if not records:
            raise ValueError("История пуста.")
        target = Path(filename)
        if target.suffix.lower() != ".csv":
            raise ValueError("Укажите файл с расширением .csv.")
        with target.open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out, delimiter=";")
            writer.writerow(("№", "Дата", "Автор", "Участок", "Тип", "PCN", "Модель",
                             "Конфигурация", "Масса", "Ед. массы", "ACN", "PCN−ACN",
                             "ACN ≤ PCN", "Давление", "Ед. давления", "Давление, МПа",
                             "Предел, МПа", "Давление ≤ предела", "Результат", "Причина",
                             "Ссылка PCN", "Источник PCN", "Ссылка ACN", "Источник ACN",
                             "Табличная масса", "Ед. табличной массы"))
            for r in records:
                section, plane, row = r["section"], r["aircraft"], r["row"] or {}
                writer.writerow((
                    r["id"], r["created_at"], csv_text(r["author"]), csv_text(section["name"]),
                    section["kind"], section["pcn"], csv_text(plane["model"]),
                    csv_text(plane["config"]), csv_text(r["mass"]), csv_text(r["unit"]),
                    row.get("acn"), r["delta"], flag(r["acn_ok"]), row.get("pressure"),
                    row.get("pressure_unit") if row.get("pressure") else "", r["mpa"],
                    r["limit"], flag(r["pressure_ok"]), r["status"], r["reason"],
                    section["url"], csv_text(section["note"]), row.get("url"),
                    csv_text(row.get("note")), row.get("mass"), row.get("mass_unit")))
        return len(records)
