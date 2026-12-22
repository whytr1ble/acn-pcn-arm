"""Офлайн-АРМ специалиста. Клиент Tkinter / ttk."""
import sqlite3
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from domain import FAIL, KG, MPA, PASS, UNKNOWN, fmt
from service import DATABASE, KINDS, ROLES, Service

INK = "#292536"
GREY = "#635F73"
ACCENT = "#8B75C9"
HOVER = "#7561AF"
PURPLE = "#58428E"
TINT = "#EEE9FB"
PAPER = "#FFFFFF"
BG = "#F5F3FA"
BORDER = "#E2DDEC"
FONT = "Segoe UI"
COLORS = {PASS: ("#DFF6EA", "#116345"), FAIL: ("#FDE7EA", "#A42C42"),
          UNKNOWN: ("#FFF3D6", "#835313")}
TITLES = {"sections": "Участки", "aircraft": "Воздушные суда",
          "acn_rows": "Таблица ACN", "users": "Пользователи",
          "new": "Новая проверка", "history": "История"}
ERRORS = (ValueError, PermissionError, OSError, sqlite3.Error)


def font(px, bold=False):
    return FONT, -px, "bold" if bold else "normal"


def panel(parent, color=PAPER, **kw):
    return tk.Frame(parent, bg=color, **kw)


def label(parent, text, size=15, color=INK, bold=False, **kw):
    return tk.Label(parent, text=text, font=font(size, bold), fg=color, padx=0,
                    pady=0, bg=parent["bg"], anchor="w", justify="left", **kw)


def card(parent, **kw):
    return panel(parent, highlightthickness=1, highlightbackground=BORDER, highlightcolor=BORDER, **kw)


def button(parent, text, command, primary=False, bg=None, fg=None):
    normal = bg or (ACCENT if primary else TINT)
    hover = HOVER if primary else ("#E4DCF7" if normal != PAPER else BG)
    tone = fg or (PAPER if primary else PURPLE)
    action = tk.Button(parent, text=text, command=command, font=font(14, True),
                       bg=normal, fg=tone, relief="flat", overrelief="flat",
                       bd=0, highlightthickness=1, highlightbackground=normal,
                       highlightcolor=PURPLE, activebackground=hover,
                       activeforeground=tone, cursor="hand2", padx=16, pady=9)
    def shade(color):
        action.configure(bg=color, highlightbackground=color)
    action.bind("<Enter>", lambda _: shade(hover))
    action.bind("<Leave>", lambda _: shade(normal))
    return action


def entry(parent, options=None, password=False, width=28):
    if options:
        box = ttk.Combobox(parent, values=list(options), state="readonly",
                           font=font(15), width=width)
        box.current(0)
        return box
    return ttk.Entry(parent, font=font(15), show="*" if password else "", width=width)


def field(parent, title, opts=None, password=False):
    label(parent, title, 14, GREY, True).pack(fill="x", pady=(0, 6))
    widget = entry(parent, opts, password)
    widget.pack(fill="x", pady=(0, 17))
    return widget


def logo(parent):
    icon = tk.Canvas(parent, width=42, height=42, bg=parent["bg"], highlightthickness=0)
    icon.create_oval(1, 1, 41, 41, fill=ACCENT, outline="")
    for x, y in ((9, 17), (33, 25)):
        icon.create_line(x, 32, y, 9, fill=PAPER, width=2)
    icon.create_line(21, 33, 21, 9, fill=PAPER, width=2, dash=(5, 4))
    return icon


def error(exc, parent):
    text = "Такая запись уже есть или нарушена связь данных." if isinstance(
        exc, sqlite3.IntegrityError) else str(exc)
    messagebox.showwarning("Проверьте данные", text, parent=parent)


class App:
    def __init__(self, root, database=DATABASE):
        self.root = root
        self.service = Service(database)
        root.title("ACN–PCN  /  Контроль аэродромных покрытий")
        root.geometry(f"1100x{min(740, root.winfo_screenheight() - 70)}")
        root.minsize(1000, 655)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        global FONT
        from tkinter import font as tkfont
        FONT = "Segoe UI" if "Segoe UI" in tkfont.families(root) else "DejaVu Sans"
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=font(14), foreground=INK, background=BG,
                        bordercolor=BORDER, focuscolor=ACCENT, troughcolor=BG)
        for control in ("TEntry", "TCombobox"):
            style.configure(control, padding=8, bordercolor=BORDER, fieldbackground=PAPER,
                            lightcolor=PAPER, darkcolor=PAPER, background=BG,
                            arrowcolor=PURPLE, arrowsize=16, insertcolor=INK,
                            selectbackground=TINT, selectforeground=PURPLE)
            style.map(control, fieldbackground=[("readonly", PAPER)],
                      foreground=[("readonly", INK)], bordercolor=[("focus", ACCENT),
                      ("active", ACCENT)], background=[("active", TINT)])
        style.configure("Treeview", rowheight=36, font=font(14), foreground=INK,
                        borderwidth=0, background=PAPER, fieldbackground=PAPER)
        style.configure("Treeview.Heading", padding=(6, 9), font=font(13, True),
                        background=BG, foreground=GREY, relief="flat",
                        lightcolor=BG, darkcolor=BG)
        style.map("Treeview.Heading", background=[("active", TINT)])
        style.map("Treeview", background=[("selected", "#E6DEFA")],
                  foreground=[("selected", "#44316E")])
        for axis in ("Vertical", "Horizontal"):
            name = axis + ".TScrollbar"
            style.configure(name, background=BORDER, troughcolor=BG, arrowcolor=GREY,
                            lightcolor=BORDER, darkcolor=BORDER, arrowsize=13)
            style.map(name, background=[("active", ACCENT), ("pressed", HOVER)])
        for prop, value in (("font", font(15)), ("background", PAPER), ("foreground", INK),
                            ("selectBackground", TINT), ("selectForeground", PURPLE)):
            root.option_add("*TCombobox*Listbox." + prop, value)
        self.login_page()

    def close(self):
        self.service.close()
        self.root.destroy()

    def clear(self):
        self.root.unbind("<Return>")
        for child in self.root.winfo_children():
            child.destroy()

    def login_page(self):
        self.service.logout()
        self.clear()
        group = card(self.root)
        group.place(relx=.5, rely=.5, width=900, height=464, anchor="center")
        brand = panel(group, TINT, padx=36, pady=40, width=454)
        brand.pack(side="left", fill="y")
        brand.pack_propagate(False)
        emblem = panel(brand, TINT)
        emblem.pack(anchor="w")
        logo(emblem).pack(side="left", padx=(0, 12))
        label(emblem, "ACN–PCN", 24, PURPLE, True).pack(side="left")
        label(brand, "Контроль прочности\nаэродромных покрытий", 25, INK,
              True).pack(anchor="w", pady=(48, 36))
        panel(brand, ACCENT, width=42, height=3).pack(anchor="w")
        label(brand, "Учебное рабочее место", 16, PURPLE, True).pack(anchor="w", pady=(22, 10))
        label(brand, "Исторический метод сравнения индексов.\n"
              "Для принятия решений о полётах\nсистема не предназначена.",
              15, GREY).pack(anchor="w")
        form = panel(group, padx=44, pady=46)
        form.pack(side="left", fill="both", expand=True)
        label(form, "Вход в систему", 26, INK, True).pack(anchor="w", pady=(0, 30))
        self.login_box = field(form, "Логин")
        self.password_box = field(form, "Пароль", password=True)
        self.signin = button(form, "Войти", self.authenticate, True)
        self.signin.pack(fill="x", pady=(7, 22))
        label(form, "Локальная база данных  •  SQLite", 14, GREY).pack(anchor="w")
        self.login_box.focus_set()
        self.root.bind("<Return>", lambda _: self.authenticate())

    def authenticate(self):
        try:
            self.user = self.service.login(self.login_box.get(), self.password_box.get())
        except ERRORS as exc:
            self.password_box.delete(0, "end")
            return error(exc, self.root)
        self.show({"expert": "new", "viewer": "history", "admin": "users"}[self.user["role"]])

    def page(self, selected):
        self.clear()
        top = panel(self.root, PAPER, padx=28, pady=9)
        top.pack(fill="x")
        logo(top).pack(side="left", padx=(0, 14))
        label(top, "ACN–PCN", 22, INK, True).pack(side="left")
        label(top, "Контроль аэродромных покрытий", 15,
              GREY).pack(side="left", padx=25)
        button(top, "Выйти", self.login_page).pack(side="right", padx=(21, 0))
        me = ROLES[self.user["role"]] + "   /   " + self.user["login"]
        label(top, me, 14, PURPLE, True).pack(side="right")
        nav = panel(self.root, PAPER, padx=21, pady=0)
        nav.pack(fill="x")
        tabs = {"admin": ("users",), "viewer": ("history",),
                "expert": ("new", "sections", "aircraft", "acn_rows", "history")}
        self.tabs = {}
        for key in tabs[self.user["role"]]:
            slot = panel(nav)
            slot.pack(side="left", padx=3)
            active = key == selected
            self.tabs[key] = button(slot, TITLES[key], lambda k=key: self.show(k),
                                    bg=PAPER, fg=PURPLE if active else GREY)
            self.tabs[key].pack()
            panel(slot, ACCENT if active else PAPER, height=3).pack(fill="x")
        panel(self.root, BORDER, height=1).pack(fill="x")
        label(self.root, "Учебный режим   •   Исторический метод ACN–PCN   •   "
              "Результат не определяет допуск к полётам", 13, GREY).pack(
                  side="bottom", pady=(7, 13))
        self.body = panel(self.root, BG, padx=32, pady=12)
        self.body.pack(fill="both", expand=True)

    def title(self, heading, hint):
        top = panel(self.body, BG)
        top.pack(fill="x", pady=(1, 15))
        text = panel(top, BG)
        text.pack(side="left")
        label(text, heading, 24, INK, True).pack(anchor="w")
        label(text, hint, 14, GREY).pack(anchor="w", pady=(5, 0))
        return top

    def show(self, selected):
        try:
            self.page(selected)
            if selected == "new":
                self.new()
            else:
                self.browse(selected)
        except ERRORS as exc:
            error(exc, self.root)
            self.login_page()

    def new(self):
        self.title("Новая проверка", "Выберите участок, конфигурацию воздушного судна и массу.")
        sections = self.service.catalog("sections")
        aircraft = self.service.catalog("aircraft")
        rows = self.service.catalog("acn_rows")
        left = card(self.body, padx=24, pady=21)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        right = card(self.body, padx=24, pady=21, width=405)
        right.pack(side="right", fill="both")
        right.pack_propagate(False)
        self.section = field(left, "Участок покрытия", [s["name"] for s in sections])
        self.plane = field(left, "Воздушное судно и конфигурация",
                           [r["model"] + "   /   " + r["config"] for r in aircraft])
        label(left, "Масса воздушного судна", 14, GREY, True).pack(anchor="w", pady=(0, 6))
        line = panel(left)
        line.pack(fill="x")
        self.mass, self.unit = entry(line, width=15), entry(line, KG, width=6)
        self.mass.pack(side="left", expand=True, fill="x", padx=(0, 9))
        self.unit.pack(side="right")
        hint = label(left, "", 13, GREY, wraplength=480)
        hint.pack(anchor="w", pady=(9, 15))
        label(right, "ПРОФИЛЬ УЧАСТКА", 13, PURPLE, True).pack(anchor="w")
        code = label(right, "", 29, PURPLE, True)
        code.pack(anchor="w", pady=(12, 19))
        panel(right, BORDER, height=1).pack(fill="x", pady=(0, 18))
        description = label(right, "", 15, INK, wraplength=353)
        description.pack(anchor="w")
        note = label(right, "", 13, GREY, wraplength=350)
        note.pack(anchor="w", side="bottom")

        def section_changed(_=None):
            section = sections[self.section.current()]
            code.config(text=section["pcn"])
            _, surface, base, category, method = section["pcn"].split("/")
            surface = {"F": "гибкое", "R": "жёсткое"}[surface]
            limit = {"W": "без ограничения", "X": "до 1,75 МПа", "Y": "до 1,25 МПа",
                     "Z": "до 0,50 МПа"}[category]
            method = "техническая" if method == "T" else "по опыту эксплуатации"
            description.config(text=f"Покрытие  ·  {surface}\n\nОснование  ·  категория {base}"
                               f"\n\nДавление  ·  {limit}\n\nОценка  ·  {method}")
            note.config(text=section["note"][:140])

        def plane_changed(_=None):
            plane = aircraft[self.plane.current()]
            values = list(dict.fromkeys((r["mass"], r["mass_unit"]) for r in rows
                                        if r["aircraft_id"] == plane["id"]))
            self.mass.delete(0, "end")
            if values:
                self.mass.insert(0, fmt(values[0][0]))
                self.unit.set(values[0][1])
            text = ", ".join(f"{fmt(v)} {u}" for v, u in values)
            hint.config(text=("В таблице ACN: " + text[:90]) if text else "Нет строк ACN.")

        def check():
            try:
                result = self.service.preview(sections[self.section.current()]["id"],
                                              aircraft[self.plane.current()]["id"],
                                              self.mass.get(), self.unit.get())
                self.result(result)
            except ERRORS as exc:
                error(exc, self.root)

        self.section.bind("<<ComboboxSelected>>", section_changed)
        self.plane.bind("<<ComboboxSelected>>", plane_changed)
        section_changed()
        plane_changed()
        self.run_check = button(left, "Проверить", check, True)
        self.run_check.pack(fill="x", side="bottom")

    def result(self, r):
        stored = "id" in r
        self.page("history" if stored else "new")
        s, a, row = r["section"], r["aircraft"], r["row"] or {}
        title = f"Проверка № {r['id']}" if stored else "Результат проверки"
        details = f"{s['name']}   /   {a['model']}   /   {r['mass']} {r['unit']}"
        if stored:
            details += f"   •   {r['author']}   •   {r['created_at'][:19].replace('T', ' ')}"
        top = self.title(title, details[:95])
        if not stored:
            self.save_btn = button(top, "Сохранить", self.save, True)
            self.save_btn.pack(side="right", padx=(9, 0))
        button(top, "К истории" if stored else "Новая проверка",
               lambda: self.show("history" if stored else "new")).pack(side="right")
        shade, fg = COLORS[r["status"]]
        notice = panel(self.body, shade, padx=20, pady=13)
        notice.pack(fill="x", pady=(0, 13))
        label(notice, r["status"], 19, fg, True).pack(anchor="w")
        label(notice, r["reason"], 14, fg, wraplength=880).pack(anchor="w", pady=(5, 0))

        def compare(value):
            if value is None:
                return "—"
            return "≤" if value else ">"

        cards = panel(self.body, BG)
        cards.pack(fill="x", pady=(0, 13))
        cards.columnconfigure((0, 1), weight=1, uniform="same")
        left = card(cards, padx=20, pady=14)
        right = card(cards, padx=20, pady=14)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        right.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        label(left, "СОПОСТАВЛЕНИЕ ACN И PCN", 13, PURPLE, True).pack(anchor="w")
        eq = f"{fmt(row.get('acn'))} {compare(r['acn_ok'])} {r['pcn_number']}"
        label(left, eq if r["acn_ok"] is not None else "Нет значения ACN",
              22, INK, True).pack(anchor="w", pady=8)
        label(left, f"PCN − ACN  =  {fmt(r['delta'])}", 15, GREY).pack(anchor="w")
        label(right, "ДАВЛЕНИЕ В ШИНАХ", 13, PURPLE, True).pack(anchor="w")
        if r["pressure_class"] == "W":
            pressure = "Без ограничения"
        elif r["pressure_ok"] is None:
            pressure = "Нет данных"
        else:
            pressure = f"{fmt(r['mpa'], 3)} {compare(r['pressure_ok'])} {fmt(r['limit'], 2)} МПа"
            if fmt(r["mpa"], 3) == fmt(r["limit"], 3) and not r["pressure_ok"]:
                pressure = "Выше предела " + fmt(r["limit"], 2) + " МПа"
        label(right, pressure, 22, INK, True).pack(anchor="w", pady=8)
        value = fmt(row.get("pressure")) + (" " + row["pressure_unit"] if row.get("pressure") else "")
        label(right, f"Категория {r['pressure_class']}   /   Исходное значение  {value}",
              14, GREY).pack(anchor="w")
        info = card(self.body, padx=20, pady=14)
        info.pack(fill="both", expand=True)
        label(info, "ХОД ПРОВЕРКИ И ИСТОЧНИКИ", 13, PURPLE, True).pack(anchor="w", pady=(0, 6))
        text = tk.Text(info, height=3, relief="flat", fg=INK, bg=PAPER, selectbackground=TINT, selectforeground=INK,
                       font=font(14),
                       wrap="word", spacing3=3, highlightthickness=0, padx=0)
        bar = ttk.Scrollbar(info, command=text.yview)
        text.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        text.pack(side="left", fill="both", expand=True)
        if r.get("trace"):
            text.insert("end", "\n".join(r["trace"]) + "\n\n")
        else:
            text.insert("end", "Архивная запись без списка правил.\n")
        text.insert("end", f"{s['kind']}   /   {s['pcn']}      •      {a['model']}   /   {a['config']}\n")
        text.insert("end", f"PCN   {s['note']}\n")
        if row:
            text.insert("end", f"ACN   {row['note']}   •   {row['surface']}/{row['base']}, "
                        f"{fmt(row['mass'])} {row['mass_unit']}\n")
        text.insert("end", s["url"])
        if row and row["url"] != s["url"]:
            text.insert("end", "\n" + row["url"])
        text.configure(state="disabled")

    def save(self):
        try:
            self.service.save()
            self.show("history")
        except ERRORS as exc:
            error(exc, self.root)

    def export(self):
        filename = filedialog.asksaveasfilename(
            title="Выгрузить историю", defaultextension=".csv",
            filetypes=[("Таблица CSV", "*.csv")], initialfile="history.csv")
        if filename:
            try:
                count = self.service.export(filename)
                messagebox.showinfo("Готово", f"Сохранено записей: {count}.\n{filename}",
                                    parent=self.root)
            except ERRORS as exc:
                error(exc, self.root)

    def browse(self, key):
        layouts = {
            "history": (("№", 54), ("Дата и время", 170), ("Автор", 95),
                        ("Участок", 150), ("ВС", 115), ("PCN", 140), ("ACN", 80), ("Итог", 158)),
            "sections": (("Участок", 210), ("Тип", 175), ("PCN", 165), ("Источник", 400)),
            "aircraft": (("Модель", 250), ("Конфигурация", 650)),
            "acn_rows": (("ВС и конфигурация", 410), ("Масса", 130), ("Покрытие", 100),
                         ("Основание", 104), ("ACN", 81), ("Давление", 124)),
            "users": (("Логин", 280), ("Роль", 290), ("Состояние", 290))
        }
        history = key == "history"
        if history:
            records = self.service.history()
        elif key == "users":
            records = self.service.users()
        else:
            records = self.service.catalog(key)
        if key == "acn_rows":
            names = {r["id"]: r["model"] + "   /   " + r["config"]
                     for r in self.service.catalog("aircraft")}
        hint = "Откройте запись для просмотра исходных данных и результата." if history else (
            "Двойной щелчок по строке открывает её для изменения.")
        top = self.title(TITLES[key], hint)
        wrap = card(self.body)
        wrap.pack(fill="both", expand=True)
        columns = [name for name, _ in layouts[key]]
        tree = self.tree = ttk.Treeview(wrap, columns=columns, show="headings", selectmode="browse")
        vertical = ttk.Scrollbar(wrap, command=tree.yview)
        horizontal = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        tree.pack(fill="both", expand=True)
        for name, width in layouts[key]:
            tree.heading(name, text=name, anchor="w")
            tree.column(name, width=width, minwidth=width-10, anchor="w")
        tree.tag_configure("even", background="#FAF9FD")
        short = {PASS: "Выполнены", FAIL: "Не выполнен", UNKNOWN: "Нет данных"}
        for idx, r in enumerate(records):
            if history:
                values = (r["id"], r["created_at"][:19].replace("T", " "), r["author"],
                          r["section"]["name"], r["aircraft"]["model"], r["section"]["pcn"],
                          fmt((r["row"] or {}).get("acn")), short[r["status"]])
            elif key == "sections":
                values = (r["name"], r["kind"], r["pcn"], r["note"])
            elif key == "aircraft":
                values = (r["model"], r["config"])
            elif key == "acn_rows":
                pressure = (fmt(r["pressure"]) + " " + r["pressure_unit"]) if r["pressure"] else "—"
                values = (names[r["aircraft_id"]], fmt(r["mass"]) + " " + r["mass_unit"],
                          r["surface"], r["base"], fmt(r["acn"]), pressure)
            else:
                values = (r["login"], ROLES[r["role"]], "Активна" if r["active"] else "Отключена")
            tree.insert("", "end", iid=str(idx), values=values, tags=("even" if idx % 2 else "odd",))
        if records:
            tree.selection_set("0")
            tree.focus("0")

        def edit(_=None):
            if tree.selection():
                record = records[int(tree.selection()[0])]
                if history:
                    self.result(record)
                else:
                    self.editor(key, record)

        if not history:
            button(top, "Добавить", lambda: self.editor(key), True).pack(side="right", padx=(9, 0))
        if records:
            if history and self.user["role"] == "expert":
                self.export_btn = button(top, "Выгрузить CSV", self.export, True)
                self.export_btn.pack(side="right", padx=(9, 0))
            button(top, "Открыть" if history else "Изменить", edit).pack(side="right")
            tree.bind("<Double-1>", edit)
            tree.bind("<Return>", edit)
        else:
            label(tree.master, "Сохранённых записей пока нет", 16, GREY).place(
                relx=.5, rely=.5, anchor="center")

    def editor(self, key, record=None):
        record = record or {}
        planes = {}
        if key == "acn_rows":
            planes = {f"{r['id']}. {r['model']} / {r['config']}": r["id"]
                      for r in self.service.catalog("aircraft")}
        source = [("url", "Ссылка на источник", None), ("note", "Примечание к источнику", None)]
        fields = {
            "sections": [("name", "Название", None), ("kind", "Тип участка", KINDS),
                         ("pcn", "PCN (59/F/B/X/U)", None)] + source,
            "aircraft": [("model", "Модель", None), ("config", "Конфигурация", None)],
            "acn_rows": [("aircraft_id", "Модель / конфигурация", planes),
                         ("mass", "Табличная масса", None), ("mass_unit", "Ед. массы", KG),
                         ("surface", "Покрытие", ("F", "R")), ("base", "Основание", "ABCD"),
                         ("acn", "Значение ACN", None), ("pressure", "Давление (если есть)", None),
                         ("pressure_unit", "Ед. давления", MPA)] + source,
            "users": [("login", "Логин", None), ("role", "Роль", list(ROLES.values())),
                      ("active", "Состояние", ("Активна", "Отключена")),
                      ("password", "Пароль (от 8 символов)", None)]
        }
        win = tk.Toplevel(self.root)
        win.title(TITLES[key])
        win.transient(self.root)
        win.grab_set()
        box = card(win, padx=24, pady=20)
        box.pack(expand=True, fill="both")
        label(box, "Изменить запись" if record else "Новая запись", 20, PURPLE, True).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        widgets = {}
        box.columnconfigure(1, weight=1)
        for i, (name, title, opts) in enumerate(fields[key], 1):
            label(box, title, 14, GREY).grid(row=i, column=0, sticky="w", padx=(0, 18))
            w = widgets[name] = entry(box, opts, name == "password", width=43)
            w.grid(row=i, column=1, sticky="ew", pady=3)
            if name in record:
                value = record[name]
                if name == "aircraft_id":
                    value = next(k for k, v in planes.items() if v == value)
                if name == "role":
                    value = ROLES[value]
                if name == "active":
                    value = "Активна" if value else "Отключена"
                if opts:
                    w.set(value)
                elif value:
                    w.insert(0, str(value))
        if key == "users" and record:
            label(box, "Оставьте пароль пустым, чтобы сохранить прежний.", 13, GREY).grid(
                row=20, columnspan=2, sticky="w")

        def commit():
            item = {k: w.get() for k, w in widgets.items()}
            try:
                if key == "users":
                    role = next(k for k, v in ROLES.items() if v == item["role"])
                    self.service.set_user(item["login"], role, item["active"] == "Активна",
                                          item["password"], record.get("id"))
                else:
                    if key == "acn_rows":
                        item["aircraft_id"] = planes[item["aircraft_id"]]
                    self.service.put(key, item, record.get("id"))
            except ERRORS as exc:
                return error(exc, win)
            win.destroy()
            self.show(key)

        actions = panel(box)
        actions.grid(row=21, columnspan=2, sticky="e", pady=(14, 0))
        button(actions, "Отмена", win.destroy).pack(side="left", padx=10)
        button(actions, "Сохранить", commit, True).pack(side="right")
        win.bind("<Escape>", lambda _: win.destroy())
        win.bind("<Return>", lambda _: commit())
        win.update_idletasks()
        win.geometry(f"+{max(0,(win.winfo_screenwidth()-win.winfo_width())//2)}"
                     f"+{max(0,(win.winfo_screenheight()-win.winfo_height())//2)}")


if __name__ == "__main__":
    window = tk.Tk()
    try:
        App(window)
    except ERRORS as exc:
        error(exc, window)
        window.destroy()
        sys.exit(1)
    window.mainloop()
