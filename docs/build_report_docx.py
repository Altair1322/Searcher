# -*- coding: utf-8 -*-
"""Сборка полноценного отчёта Этап 1–2 в DOCX."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


OUT = Path(__file__).resolve().parent / "Отчет_Этап1_Этап2_Очередь_просмотра.docx"


def set_run_font(run, size=12, bold=False, italic=False, name="Times New Roman"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


def add_para(doc, text, *, size=12, bold=False, italic=False, align="left", space_after=6, first_line=False):
    p = doc.add_paragraph()
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "justify":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == "right":
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    if first_line:
        pf.first_line_indent = Cm(1.25)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, italic=italic)
    return p


def add_heading_custom(doc, text, level=1):
    sizes = {0: 18, 1: 16, 2: 14, 3: 13}
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(14 if level <= 1 else 10)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    set_run_font(run, size=sizes.get(level, 13), bold=True)
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        if p.runs:
            p.runs[0].text = item
            set_run_font(p.runs[0])
        else:
            run = p.add_run(item)
            set_run_font(run)


def add_numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        if p.runs:
            p.runs[0].text = item
            set_run_font(p.runs[0])
        else:
            run = p.add_run(item)
            set_run_font(run)


def set_cell_text(cell, text, *, bold=False, size=10):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)


def add_table(doc, headers, rows, col_widths=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], h, bold=True, size=10)
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, value in enumerate(row):
            set_cell_text(table.rows[r_idx].cells[c_idx], str(value), size=10)
    if col_widths:
        for row in table.rows:
            for idx, width in enumerate(col_widths):
                row.cells[idx].width = Cm(width)
    doc.add_paragraph()
    return table


def add_code(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.left_indent = Cm(0.5)
    run = p.add_run(text)
    set_run_font(run, size=10, name="Consolas")
    return p


def build():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(1.5)

    # Title page
    for _ in range(3):
        doc.add_paragraph()
    add_para(doc, "ОТЧЁТ", size=22, bold=True, align="center", space_after=18)
    add_para(
        doc,
        "по проектированию программного обеспечения",
        size=14,
        align="center",
        space_after=8,
    )
    add_para(
        doc,
        "«Очередь просмотра» (WatchQueue)",
        size=16,
        bold=True,
        align="center",
        space_after=24,
    )
    add_para(doc, "Этап 1. Планирование и анализ требований", size=13, align="center", space_after=4)
    add_para(doc, "Этап 2. Проектирование (Design)", size=13, align="center", space_after=4)
    add_para(doc, "User Stories, требования и тест‑кейсы", size=13, align="center", space_after=28)
    add_para(doc, "Тип системы: локальный веб‑сервис", size=12, align="center", space_after=4)
    add_para(doc, "Стек: FastAPI + SQLite + OMDb API + статический UI", size=12, align="center", space_after=4)
    add_para(doc, "Адрес запуска: http://127.0.0.1:8765", size=12, align="center", space_after=40)
    add_para(doc, "Документ подготовлен по реализованному приложению", size=11, italic=True, align="center")
    add_para(doc, "в репозитории Searcher", size=11, italic=True, align="center", space_after=40)
    add_para(doc, "2026", size=12, align="center")
    doc.add_page_break()

    # Contents
    add_heading_custom(doc, "Содержание", level=1)
    toc = [
        "1. Этап 1. Планирование и анализ требований",
        "   1.1. Цель проекта",
        "   1.2. Проблема и обоснование",
        "   1.3. Заинтересованные стороны",
        "   1.4. Область проекта (Scope)",
        "   1.5. Ограничения и допущения",
        "   1.6. Нефункциональные требования",
        "   1.7. Функциональные требования",
        "   1.8. Источники данных о фильме",
        "   1.9. Риски",
        "   1.10. Критерии приёмки этапа 1",
        "2. User Stories и требования к функционалу",
        "3. Тест‑кейсы",
        "4. Этап 2. Проектирование (Design)",
        "   4.1. Архитектурный стиль",
        "   4.2. Стек и обоснование",
        "   4.3. Структура модулей",
        "   4.4. Модель данных",
        "   4.5. Проектирование API",
        "   4.6. Алгоритм планировщика",
        "   4.7. Проектирование UI",
        "   4.8. Переносимость",
        "   4.9. Обработка ошибок",
        "   4.10. Стратегия тестирования",
        "   4.11. Трассируемость",
        "   4.12. Итог этапа проектирования",
        "5. Приложения",
    ]
    for line in toc:
        add_para(doc, line, size=12, space_after=2)
    doc.add_page_break()

    # ========== STAGE 1 ==========
    add_heading_custom(doc, "1. Этап 1. Планирование и анализ требований", level=1)

    add_heading_custom(doc, "1.1. Цель проекта", level=2)
    add_para(
        doc,
        "Создать локальный веб‑сервис, который позволяет пользователю решать задачу планирования просмотра "
        "фильмов и сериалов без облачной регистрации и без обязательного специализированного ПО на целевом компьютере.",
        align="justify",
        first_line=True,
    )
    add_para(doc, "Система должна обеспечивать:", align="justify")
    add_bullets(
        doc,
        [
            "локальную регистрацию и вход без внешних провайдеров авторизации;",
            "формирование персональной очереди планируемых просмотров (фильмы и сериалы);",
            "получение метаданных фильма/сериала через внешний API (OMDb);",
            "расчёт, сколько времени займёт очередь и что успеется за заданное свободное время;",
            "перенос решения на другой компьютер копированием папки (флешка), без Docker/Node и без обязательного облака.",
        ],
    )

    add_heading_custom(doc, "1.2. Проблема и обоснование", level=2)
    add_para(
        doc,
        "Пользователь часто накапливает список фильмов и сериалов, но не понимает, сколько времени займёт весь список, "
        "что реально успеть за короткий промежуток (например, 90 минут) и как вести прогресс по сериалу "
        "(просмотренные серии и минуты текущей серии).",
        align="justify",
        first_line=True,
    )
    add_para(
        doc,
        "Система решает эту задачу локально: данные пользователя и очередь хранятся в одном файле SQLite рядом с приложением, "
        "а веб‑интерфейс доступен через браузер по адресу http://127.0.0.1:8765.",
        align="justify",
        first_line=True,
    )

    add_heading_custom(doc, "1.3. Заинтересованные стороны", level=2)
    add_table(
        doc,
        ["Роль", "Интерес"],
        [
            ["Конечный пользователь", "Очередь просмотра, план по свободному времени, понятные ошибки"],
            ["Владелец / разработчик проекта", "Простая архитектура, переносимость, покрытие тестами"],
            ["Внешний сервис OMDb", "Источник метаданных (год, длительность фильма, тип)"],
        ],
        col_widths=[5, 11],
    )

    add_heading_custom(doc, "1.4. Область проекта (Scope)", level=2)
    add_heading_custom(doc, "1.4.1. Входит в MVP (реализовано)", level=3)
    add_numbered(
        doc,
        [
            "Локальная регистрация и вход (JWT).",
            "Поиск по OMDb и ручное добавление тайтла.",
            "Очередь: добавление, правка прогресса/длительности, смена статуса, удаление, смена порядка.",
            "Планировщик: сводка по очереди и план сессии на N минут.",
            "Единый обработчик ошибок с кодами и понятными сообщениями на русском языке.",
            "UI в браузере (одна страница).",
            "Перенос папкой: start.bat, SQLite, .env, README.",
            "Юнит‑ и API‑тесты (pytest).",
        ],
    )
    add_heading_custom(doc, "1.4.2. Не входит в текущую версию", level=3)
    add_bullets(
        doc,
        [
            "OAuth / социальные сети / восстановление пароля по почте;",
            "облачная синхронизация между устройствами;",
            "автоматическое получение числа серий и средней длины серии из OMDb (сервис это не отдаёт — ввод вручную);",
            "мобильное приложение, Docker, отдельный frontend‑сборочный пайплайн;",
            "рекомендации контента, рейтинги, трейлеры.",
        ],
    )

    add_heading_custom(doc, "1.5. Ограничения и допущения", level=2)
    add_table(
        doc,
        ["Тип", "Описание"],
        [
            ["Техническое", "Python 3.10+, Windows как основная среда запуска"],
            ["Переносимость", "Копирование папки проекта; без спец. ПО кроме Python"],
            ["Сеть", "Поиск OMDb требует интернет и OMDB_API_KEY; очередь и план работают офлайн по сохранённым данным"],
            ["Безопасность", "Локальный сервис на 127.0.0.1; не рассчитан на публичный интернет"],
            ["Данные сериала", "episode_count и avg_episode_minutes вводятся пользователем"],
            ["Аутентификация", "Пароли хешируются PBKDF2-SHA256; сессия — Bearer JWT"],
        ],
        col_widths=[4, 12],
    )

    add_heading_custom(doc, "1.6. Нефункциональные требования (NFR)", level=2)
    add_table(
        doc,
        ["ID", "Требование", "Критерий"],
        [
            ["NFR-01", "Понятные ошибки", "JSON {error:{code,message,details}}, текст на русском"],
            ["NFR-02", "Локальность", "БД — файл data/app.db"],
            ["NFR-03", "Переносимость", "Запуск через start.bat / main.py, без Docker"],
            ["NFR-04", "Изоляция пользователей", "Очередь одного пользователя недоступна другому"],
            ["NFR-05", "Тестируемость", "Планировщик — чистые функции; pytest"],
            ["NFR-06", "Логирование", "Файл logs/app.log"],
            ["NFR-07", "Валидация входа", "Имя: латиница/цифры/_/-, 3–32; пароль ≥ 4"],
        ],
        col_widths=[2.2, 4.5, 9.3],
    )

    add_heading_custom(doc, "1.7. Функциональные требования (сводка)", level=2)
    add_table(
        doc,
        ["ID", "Требование"],
        [
            ["FR-01", "Регистрация локального пользователя"],
            ["FR-02", "Вход и получение токена"],
            ["FR-03", "Получение профиля текущего пользователя"],
            ["FR-04", "Поиск фильмов/сериалов через OMDb"],
            ["FR-05", "Добавление в очередь из поиска (по external_id)"],
            ["FR-06", "Ручное добавление фильма/сериала"],
            ["FR-07", "Просмотр своей очереди с остатком времени"],
            ["FR-08", "Изменение прогресса, длительности, статуса"],
            ["FR-09", "Удаление элемента и пересчёт позиций"],
            ["FR-10", "Изменение порядка очереди"],
            ["FR-11", "Сводка: суммарное оставшееся время"],
            ["FR-12", "План сессии по available_minutes"],
            ["FR-13", "Единый формат ошибок"],
        ],
        col_widths=[2.5, 13.5],
    )

    add_heading_custom(doc, "1.8. Источники данных о фильме", level=2)
    add_para(doc, "Через OMDb (при наличии ключа):", align="justify")
    add_bullets(
        doc,
        [
            "название;",
            "год выпуска;",
            "тип (movie / series);",
            "длительность фильма (Runtime → минуты);",
            "постер (если есть).",
        ],
    )
    add_para(
        doc,
        "Не приходит из OMDb и задаётся вручную для сериала: число серий; средняя продолжительность серии.",
        align="justify",
        first_line=True,
    )

    add_heading_custom(doc, "1.9. Риски этапа анализа", level=2)
    add_table(
        doc,
        ["Риск", "Влияние", "Митигация"],
        [
            ["OMDb не даёт серии", "Нельзя автозаполнить сериал", "Ручной ввод / форма после поиска"],
            ["Нет ключа API", "Поиск недоступен", "Понятная ошибка + ручное добавление"],
            ["Порт 8765 занят", "Не стартует сервер", "Остановить старый процесс / сменить порт"],
            ["Потеря .env при переносе", "Поиск снова не работает", "Хранить .env в папке проекта на флешке"],
        ],
        col_widths=[5, 5, 6],
    )

    add_heading_custom(doc, "1.10. Критерии приёмки этапа 1", level=2)
    add_bullets(
        doc,
        [
            "Список FR/NFR согласован со стеком FastAPI + SQLite + OMDb.",
            "Описаны границы MVP.",
            "User Stories и тест‑кейсы покрывают ключевой функционал.",
            "Учтена переносимость «через флешку».",
        ],
    )
    doc.add_page_break()

    # ========== USER STORIES ==========
    add_heading_custom(doc, "2. User Stories и требования к функционалу", level=1)
    add_para(
        doc,
        "Формат: «Как … я хочу … чтобы …». Приоритет всех приведённых историй — Must (обязательно для MVP). "
        "Критерии приёмки сформулированы как проверяемые условия.",
        align="justify",
        first_line=True,
    )

    stories = [
        (
            "US-01. Локальная регистрация",
            "Как новый пользователь, я хочу зарегистрироваться логином и паролем без внешних сервисов, "
            "чтобы хранить свою очередь на этом компьютере.",
            "FR-01, NFR-07",
            [
                "При валидных данных создаётся пользователь, ответ 201.",
                "Повтор того же имени → 409, код USERNAME_TAKEN, понятное сообщение.",
                "Некорректное имя (кириллица и т.п.) → 422, код VALIDATION_ERROR.",
                "Пароль хранится только как хеш.",
            ],
        ),
        (
            "US-02. Вход в систему",
            "Как зарегистрированный пользователь, я хочу войти и получить токен, чтобы работать со своей очередью.",
            "FR-02, FR-03",
            [
                "Верный логин/пароль → 200 и access_token.",
                "Неверный пароль → 401, код AUTH_INVALID.",
                "GET /api/auth/me с токеном возвращает id и username.",
                "Без токена защищённые методы → 401, код UNAUTHORIZED.",
            ],
        ),
        (
            "US-03. Поиск информации о фильме/сериале",
            "Как авторизованный пользователь, я хочу искать тайтл по названию через API, "
            "чтобы быстро получить год, тип и (для фильма) длительность.",
            "FR-04",
            [
                "При валидном OMDB_API_KEY поиск возвращает список совпадений.",
                "Без ключа → 503, код EXTERNAL_API_UNAVAILABLE, текст про .env.",
                "Пустой запрос → 422.",
                "Ничего не найдено → 404, код MOVIE_NOT_FOUND (или понятное сообщение в UI).",
            ],
        ),
        (
            "US-04. Формирование очереди просмотров",
            "Как пользователь, я хочу добавлять фильмы и сериалы в очередь (из поиска или вручную), "
            "менять порядок и удалять, чтобы вести список планируемых просмотров.",
            "FR-05…FR-10, NFR-04",
            [
                "Фильм добавляется с runtime_minutes.",
                "Сериал добавляется только при наличии episode_count и avg_episode_minutes, иначе MEDIA_INCOMPLETE.",
                "Очередь другого пользователя не видна и не редактируется.",
                "PUT /api/queue/reorder принимает полный список id текущей очереди.",
                "Удаление пересчитывает position.",
            ],
        ),
        (
            "US-05. Учёт прогресса просмотра",
            "Как пользователь, я хочу отмечать, сколько уже посмотрел (минуты фильма / серии сериала), "
            "чтобы план считался по остатку, а не с нуля.",
            "FR-08",
            [
                "Для фильма progress_minutes не может превышать длительность.",
                "Для сериала progress_episode не превышает число серий; минуты текущей серии < средней длины серии.",
                "Статус done выставляет полный прогресс и remaining_minutes = 0.",
                "При частичном прогрессе статус переходит в watching.",
            ],
        ),
        (
            "US-06. План просмотра по свободному времени",
            "Как пользователь, я хочу указать, сколько минут у меня свободно, "
            "чтобы увидеть, что успею посмотреть из очереди и сколько займёт вся очередь.",
            "FR-11, FR-12",
            [
                "GET /api/plan/summary возвращает сумму остатков по позициям.",
                "POST /api/plan/session с available_minutes возвращает сегменты плана.",
                "Если времени меньше длины элемента — сегмент partial: true.",
                "Для сериала указываются полные серии и минуты незаконченной серии.",
                "Пустая очередь / всё уже просмотрено → QUEUE_EMPTY.",
                "Отрицательное время → INVALID_TIME.",
            ],
        ),
        (
            "US-07. Понятные ошибки",
            "Как пользователь, я хочу видеть понятные сообщения об ошибках, "
            "чтобы понимать, что исправить (ключ API, данные сериала, логин и т.д.).",
            "FR-13, NFR-01",
            [
                "Все бизнес‑ошибки имеют code и message на русском.",
                "Ошибки валидации Pydantic приводятся к VALIDATION_ERROR без traceback в UI.",
                "Сообщение отображается в баннере веб‑интерфейса.",
            ],
        ),
        (
            "US-08. Перенос на флешку",
            "Как пользователь, я хочу скопировать папку проекта на другой ПК и запустить сервис, "
            "чтобы пользоваться очередью без установки спец. ПО (кроме Python).",
            "NFR-02, NFR-03",
            [
                "Есть start.bat, README.txt, requirements.txt, .env.example.",
                "БД — один файл data/app.db.",
                "После копирования папки сервис стартует командой запуска.",
            ],
        ),
    ]

    for title, story, refs, criteria in stories:
        add_heading_custom(doc, title, level=2)
        add_para(doc, story, align="justify", first_line=True)
        add_para(doc, f"Связанные требования: {refs}", italic=True)
        add_para(doc, "Критерии приёмки:", bold=True, space_after=4)
        add_numbered(doc, criteria)

    doc.add_page_break()

    # ========== TEST CASES ==========
    add_heading_custom(doc, "3. Тест‑кейсы", level=1)
    add_para(
        doc,
        "Обозначения: P — позитивный сценарий, N — негативный. "
        "Столбец «Авто» показывает покрытие существующими автотестами pytest.",
        align="justify",
        first_line=True,
    )

    add_heading_custom(doc, "3.1. Auth (US-01 / US-02)", level=2)
    add_table(
        doc,
        ["ID", "Story", "Тип", "Шаги / предусловия", "Ожидаемый результат", "Авто"],
        [
            ["TC-A01", "US-01", "P", "POST /register alice/secret1", "201, пользователь создан", "да"],
            ["TC-A02", "US-01", "N", "Повторная регистрация alice", "409, USERNAME_TAKEN", "да"],
            ["TC-A03", "US-01", "N", "Имя «борис»", "422, VALIDATION_ERROR", "да"],
            ["TC-A04", "US-02", "P", "Login верными данными", "200, access_token", "да"],
            ["TC-A05", "US-02", "N", "Неверный пароль", "401, AUTH_INVALID", "да"],
            ["TC-A06", "US-02", "P", "GET /api/auth/me", "200, username совпадает", "да"],
            ["TC-A07", "US-02", "N", "GET /api/queue без токена", "401, UNAUTHORIZED", "да"],
        ],
        col_widths=[1.8, 1.6, 1.1, 4.5, 4.5, 1.3],
    )

    add_heading_custom(doc, "3.2. OMDb (US-03)", level=2)
    add_table(
        doc,
        ["ID", "Story", "Тип", "Шаги / предусловия", "Ожидаемый результат", "Авто"],
        [
            ["TC-M01", "US-03", "N", "Ключ не задан, поиск matrix", "503, текст про OMDB_API_KEY", "да"],
            ["TC-M02", "US-03", "N", "Таймаут сети (mock)", "503, «не ответил вовремя»", "да"],
            ["TC-M03", "US-03", "P", "Валидный ключ, поиск в UI", "Список совпадений с годом/типом", "вручную"],
            ["TC-M04", "US-03", "P", "Mock fetch_movie", "runtime, year, type=movie", "да"],
        ],
        col_widths=[1.8, 1.6, 1.1, 4.5, 4.5, 1.3],
    )

    add_heading_custom(doc, "3.3. Очередь и прогресс (US-04 / US-05)", level=2)
    add_table(
        doc,
        ["ID", "Story", "Тип", "Шаги / предусловия", "Ожидаемый результат", "Авто"],
        [
            ["TC-Q01", "US-04", "P", "Сериал 3×40 + фильм 120", "Оба в очереди, остаток 240", "да"],
            ["TC-Q02", "US-04", "N", "Сериал без числа серий", "422, MEDIA_INCOMPLETE", "да"],
            ["TC-Q03", "US-04", "P", "Alice/Bob изоляция", "У Bob пусто; чужой id → 404", "да"],
            ["TC-Q04", "US-04", "P", "reorder [film, show]", "Новый порядок сохранён", "да"],
            ["TC-Q05", "US-05", "N", "Фильм 50, progress=80", "422, ошибка длительности", "да"],
            ["TC-Q06", "US-05", "P", "status=done", "remaining=0, статус done", "да"],
            ["TC-Q07", "US-04", "P", "Ручное добавление в UI", "Элемент виден, есть остаток", "вручную"],
            ["TC-Q08", "US-05", "N", "Серия progress_minutes ≥ avg", "422, увеличить число серий", "частично"],
        ],
        col_widths=[1.8, 1.6, 1.1, 4.5, 4.5, 1.3],
    )

    add_heading_custom(doc, "3.4. Планировщик (US-06)", level=2)
    add_table(
        doc,
        ["ID", "Story", "Тип", "Шаги / предусловия", "Ожидаемый результат", "Авто"],
        [
            ["TC-P01", "US-06", "P", "Очередь 240, план 90", "2 сер. + 10 мин; total 240", "да"],
            ["TC-P02", "US-06", "P", "План 300", "Оба целиком, unused=60", "да"],
            ["TC-P03", "US-06", "N", "Пустая очередь", "QUEUE_EMPTY", "да"],
            ["TC-P04", "US-06", "P", "available=0", "Сегментов нет", "да"],
            ["TC-P05", "US-06", "N", "available=-5", "INVALID_TIME", "да"],
            ["TC-P06", "US-06", "N", "Сериал без данных", "MEDIA_INCOMPLETE", "да"],
            ["TC-P07", "US-06", "P", "Фильм 120, окно 40", "partial, 40 мин", "да"],
            ["TC-P08", "US-06", "P", "Progress 30 мин, окно 20", "1 серия + 10 мин", "да"],
            ["TC-P09", "US-06", "P", "Первый элемент done", "Берётся следующий", "да"],
            ["TC-P10", "US-06", "P", "GET /plan/summary", "Сумма remaining", "да"],
            ["TC-P11", "US-06", "P", "UI план на 90", "Текст «2 сер., ещё 10 мин»", "вручную"],
        ],
        col_widths=[1.8, 1.6, 1.1, 4.5, 4.5, 1.3],
    )

    add_heading_custom(doc, "3.5. Ошибки и переносимость (US-07 / US-08)", level=2)
    add_table(
        doc,
        ["ID", "Story", "Тип", "Шаги / предусловия", "Ожидаемый результат", "Авто"],
        [
            ["TC-E01", "US-07", "P", "Любая бизнес‑ошибка", "Есть error.code и message", "да"],
            ["TC-E02", "US-07", "P", "Невалидное тело", "Нет падения сериализации", "да"],
            ["TC-E03", "US-08", "P", "Копия на другой ПК + start.bat", "UI открывается, БД сохранена", "вручную"],
            ["TC-E04", "—", "P", "GET /api/health и GET /", "status=ok, HTML с заголовком", "да"],
        ],
        col_widths=[1.8, 1.6, 1.1, 4.5, 4.5, 1.3],
    )
    doc.add_page_break()

    # ========== STAGE 2 ==========
    add_heading_custom(doc, "4. Этап 2. Проектирование (Design)", level=1)

    add_heading_custom(doc, "4.1. Архитектурный стиль", level=2)
    add_para(
        doc,
        "Клиент‑серверная локальная архитектура с разделением слоёв представления, API, домена и инфраструктуры.",
        align="justify",
        first_line=True,
    )
    add_bullets(
        doc,
        [
            "Presentation: статический UI (index.html + app.js + style.css), отдаётся FastAPI.",
            "API layer: роутеры FastAPI (auth, movies, queue, plan).",
            "Domain: планировщик (scheduler.py) — чистая логика без HTTP и БД.",
            "Application services: queue_logic.py — операции очереди.",
            "Infrastructure: SQLite (SQLAlchemy), OMDb (movie_client.py), JWT/хеши (security.py).",
        ],
    )
    add_para(doc, "Схема взаимодействия:", bold=True)
    add_code(
        doc,
        "Браузер UI\n"
        "    │  HTTP JSON + Bearer JWT\n"
        "    ▼\n"
        "FastAPI (app/main.py)\n"
        "    ├── routers/auth.py\n"
        "    ├── routers/movies.py\n"
        "    ├── routers/queue.py\n"
        "    └── routers/plan.py\n"
        "            │\n"
        "            ├── queue_logic.py ──► models (SQLite)\n"
        "            ├── scheduler.py   (чистые функции)\n"
        "            └── movie_client.py ──► OMDb API",
    )

    add_heading_custom(doc, "4.2. Выбранный стек и обоснование", level=2)
    add_table(
        doc,
        ["Компонент", "Выбор", "Почему"],
        [
            ["Backend", "FastAPI", "REST, валидация Pydantic, OpenAPI"],
            ["БД", "SQLite", "Один файл → удобный перенос на флешку"],
            ["ORM", "SQLAlchemy 2.x", "Модели, сессии, создание таблиц"],
            ["Auth", "JWT + PBKDF2", "Без внешней регистрации, достаточно для localhost"],
            ["HTTP‑клиент", "httpx", "Запросы к OMDb"],
            ["UI", "Vanilla JS", "Без Node/сборки — проще переносить"],
            ["Тесты", "pytest + TestClient", "Юнит планировщика + API"],
        ],
        col_widths=[3.5, 4, 8.5],
    )

    add_heading_custom(doc, "4.3. Структура модулей", level=2)
    add_code(
        doc,
        "Searcher/\n"
        "  app/\n"
        "    main.py, config.py, database.py, models.py\n"
        "    schemas.py, security.py, deps.py, errors.py\n"
        "    scheduler.py, queue_logic.py, movie_client.py\n"
        "    routers/, static/\n"
        "  tests/\n"
        "  data/app.db, logs/app.log\n"
        "  start.bat, main.py, requirements.txt, .env",
    )

    add_heading_custom(doc, "4.4. Модель данных", level=2)
    add_para(doc, "Сущность User: id, username (unique), password_hash, created_at; связь 1:N с QueueItem.", align="justify")
    add_para(
        doc,
        "Сущность MediaItem: external_id (IMDb tt… или local-…), title, year, type (movie|series), "
        "runtime_minutes, episode_count, avg_episode_minutes, poster.",
        align="justify",
    )
    add_para(
        doc,
        "Сущность QueueItem: user_id, media_item_id, position, status (planned|watching|done), "
        "progress_episode, progress_minutes и снимки длительности на элементе очереди.",
        align="justify",
    )
    add_para(doc, "Ключевые инварианты:", bold=True)
    add_numbered(
        doc,
        [
            "Очередь всегда принадлежит одному user_id.",
            "Для movie планирование требует runtime_minutes > 0.",
            "Для series нужны episode_count > 0 и avg_episode_minutes > 0.",
            "Остаток = полное время − уже просмотренное (с учётом прогресса).",
        ],
    )

    add_heading_custom(doc, "4.5. Проектирование API", level=2)
    add_heading_custom(doc, "4.5.1. Auth", level=3)
    add_table(
        doc,
        ["Метод", "Путь", "Назначение"],
        [
            ["POST", "/api/auth/register", "Регистрация"],
            ["POST", "/api/auth/login", "Токен"],
            ["GET", "/api/auth/me", "Текущий пользователь"],
        ],
        col_widths=[2.5, 5, 8.5],
    )
    add_heading_custom(doc, "4.5.2. Movies / Queue / Plan", level=3)
    add_table(
        doc,
        ["Метод", "Путь", "Назначение"],
        [
            ["GET", "/api/movies/search?q=", "Поиск OMDb"],
            ["GET", "/api/queue", "Список очереди"],
            ["POST", "/api/queue", "Добавить (search id или manual)"],
            ["PATCH", "/api/queue/{id}", "Прогресс/статус/длительность"],
            ["DELETE", "/api/queue/{id}", "Удалить"],
            ["PUT", "/api/queue/reorder", "Новый порядок ids"],
            ["GET", "/api/plan/summary", "Суммарный остаток"],
            ["POST", "/api/plan/session", "План на available_minutes"],
            ["GET", "/api/health", "Healthcheck"],
            ["GET", "/", "UI"],
        ],
        col_widths=[2.5, 5.5, 8],
    )
    add_para(doc, "Формат ошибки:", bold=True)
    add_code(
        doc,
        '{\n'
        '  "error": {\n'
        '    "code": "MEDIA_INCOMPLETE",\n'
        '    "message": "Для «Пилот» не хватает данных: ...",\n'
        '    "details": { "title": "Пилот" }\n'
        "  }\n"
        "}",
    )
    add_para(
        doc,
        "Основные коды: USERNAME_TAKEN, AUTH_INVALID, UNAUTHORIZED, VALIDATION_ERROR, MEDIA_INCOMPLETE, "
        "QUEUE_EMPTY, INVALID_TIME, INVALID_ORDER, MOVIE_NOT_FOUND, EXTERNAL_API_UNAVAILABLE, NOT_FOUND, INTERNAL.",
        align="justify",
    )

    add_heading_custom(doc, "4.6. Алгоритм планировщика", level=2)
    add_para(
        doc,
        "Вход: упорядоченный список WatchUnit и available_minutes. Алгоритм plan_session:",
        align="justify",
        first_line=True,
    )
    add_numbered(
        doc,
        [
            "Валидация времени (< 0 → ошибка INVALID_TIME).",
            "Отфильтровать позиции с remaining > 0.",
            "Если таких нет → QUEUE_EMPTY.",
            "Идти по очереди, пока есть свободные минуты: взять min(unused, remaining); для сериала посчитать полные серии и хвост минут; добавить сегмент.",
            "Вернуть сообщение: очередь целиком влезла / только часть / времени 0.",
        ],
    )
    add_para(doc, "Формулы:", bold=True)
    add_bullets(
        doc,
        [
            "Фильм: remaining = runtime − progress_minutes.",
            "Сериал: total = episode_count × avg_episode_minutes; watched = progress_episode × avg + progress_minutes; remaining = total − watched.",
        ],
    )

    add_heading_custom(doc, "4.7. Проектирование UI", level=2)
    add_para(doc, "Одна страница, два режима:", align="justify")
    add_numbered(
        doc,
        [
            "Гость: вкладки «Вход» / «Регистрация».",
            "Авторизован: поиск OMDb; ручное добавление; блок «Свободное время» и результат плана; список очереди с полями прогресса и кнопками выше/ниже/готово/удалить.",
        ],
    )
    add_para(doc, "Ошибки показываются в баннере (error.message).", align="justify")

    add_heading_custom(doc, "4.8. Переносимость (deployment design)", level=2)
    add_numbered(
        doc,
        [
            "Установка зависимостей в .venv один раз.",
            "Настройка .env (OMDB_API_KEY=…).",
            "Запуск start.bat → uvicorn на 127.0.0.1:8765.",
            "Копирование всей папки на флешку = перенос кода + БД + настроек.",
        ],
    )
    add_para(
        doc,
        "Артефакты переноса: app/, data/app.db, .env, .venv (или повторный pip install), start.bat, README.txt.",
        align="justify",
    )

    add_heading_custom(doc, "4.9. Обработка ошибок", level=2)
    add_numbered(
        doc,
        [
            "AppError — доменные/бизнес‑ошибки.",
            "RequestValidationError — входные данные (нормализация в русский текст).",
            "HTTPException — обёртка в общий JSON.",
            "Неперехваченные исключения → 500 INTERNAL + запись в лог.",
        ],
    )

    add_heading_custom(doc, "4.10. Стратегия тестирования", level=2)
    add_table(
        doc,
        ["Уровень", "Что проверяем", "Где"],
        [
            ["Unit", "Планировщик, парсинг runtime/year", "tests/test_scheduler.py, test_movie_client.py"],
            ["API", "Auth, изоляция очереди, plan, ошибки", "tests/test_api.py"],
            ["Manual / UI", "Регистрация, план в браузере, OMDb с ключом", "чек‑лист TC‑* «вручную»"],
        ],
        col_widths=[3, 6, 7],
    )

    add_heading_custom(doc, "4.11. Трассируемость: Story → Design → Tests", level=2)
    add_table(
        doc,
        ["User Story", "Модули дизайна", "Основные TC"],
        [
            ["US-01", "routers/auth.py, security.py", "TC-A01…A03"],
            ["US-02", "auth, deps.py", "TC-A04…A07"],
            ["US-03", "movie_client.py, routers/movies.py", "TC-M01…M04"],
            ["US-04", "queue_logic.py, routers/queue.py", "TC-Q01…Q04, Q07"],
            ["US-05", "queue_logic.update_queue_item", "TC-Q05, Q06, Q08"],
            ["US-06", "scheduler.py, routers/plan.py", "TC-P01…P11"],
            ["US-07", "main.py handlers, errors.py", "TC-E01, E02"],
            ["US-08", "start.bat, SQLite, README", "TC-E03"],
        ],
        col_widths=[2.5, 7.5, 6],
    )

    add_heading_custom(doc, "4.12. Итог этапа проектирования", level=2)
    add_para(
        doc,
        "Спроектирована и реализована локальная система с чётким разделением транспорта (HTTP/UI), "
        "домена планирования, хранения (SQLite) и внешнего каталога (OMDb). "
        "Это обеспечивает тестируемость планировщика, понятные ошибки и перенос решения копированием каталога.",
        align="justify",
        first_line=True,
    )
    doc.add_page_break()

    # ========== APPENDICES ==========
    add_heading_custom(doc, "5. Приложения", level=1)

    add_heading_custom(doc, "Приложение A. Пример успешного плана", level=2)
    add_para(doc, "Очередь: сериал 3×40 + фильм 120. Запрос: available_minutes = 90.", align="justify")
    add_para(doc, "Результат:", bold=True)
    add_bullets(
        doc,
        [
            "total_remaining_minutes = 240;",
            "сегмент: «2 сер., ещё 10 мин (90 мин)»;",
            "фильм в этот слот не попадает.",
        ],
    )

    add_heading_custom(doc, "Приложение B. Минимальный состав .env", level=2)
    add_code(
        doc,
        "DATABASE_URL=sqlite:///./data/app.db\n"
        "SECRET_KEY=...\n"
        "OMDB_API_KEY=<ключ_без_url>\n"
        "TOKEN_EXPIRE_MINUTES=10080",
    )
    add_para(
        doc,
        "Ключ OMDb указывается только как значение (например, 1d5d65c0), без URL и без префикса apikey=.",
        align="justify",
    )

    add_heading_custom(doc, "Приложение C. Запуск тестов", level=2)
    add_code(doc, r".venv\Scripts\python -m pytest -q")
    add_para(
        doc,
        "Ожидаемо: набор автотестов auth/queue/plan/scheduler/movie_client проходит успешно.",
        align="justify",
    )

    add_heading_custom(doc, "Приложение D. Глоссарий", level=2)
    add_table(
        doc,
        ["Термин", "Определение"],
        [
            ["Очередь", "Упорядоченный список планируемых просмотров пользователя"],
            ["План сессии", "Разбиение свободных минут на сегменты просмотра по порядку очереди"],
            ["WatchUnit", "Доменная единица планирования (фильм или сериал с прогрессом)"],
            ["OMDb", "Внешний API метаданных фильмов и сериалов"],
            ["MVP", "Минимально жизнеспособная версия продукта"],
        ],
        col_widths=[4, 12],
    )

    add_para(doc, "", space_after=20)
    add_para(
        doc,
        "Конец документа.",
        italic=True,
        align="center",
    )

    doc.save(OUT)
    print(f"Saved: {OUT}")


if __name__ == "__main__":
    build()
