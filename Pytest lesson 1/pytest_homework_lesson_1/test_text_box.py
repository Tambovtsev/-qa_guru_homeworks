from dataclasses import asdict, dataclass

import pytest

# Результаты сравнения запусков из предыдущего урока (без PageFactory и с PageFactory):
# - PageObject: 25 тестов — 21 passed, 4 failed:
#   2 e-mail, которые HTML5 считает валидными (john.doe@com, john@missing-dot),
#   и 2 HTML-payload'а (<script>, <div>), которые страница вставляет через innerHTML.
# - PageFactory: 25 тестов — 10 passed, 15 failed:
#   дополнительно PageFactory ждёт видимости каждого элемента, поэтому скрытый #output
#   при невалидном e-mail выбрасывает ElementNotVisibleException вместо возврата None;
#   open() в PageFactory-версии возвращает None, поэтому цепочка
#   TextBoxPage(driver).open().fill_form(...) падает с AttributeError.
# Вывод: логика формы одинаковая, но PageFactory-обёртка строже ждёт видимость
# элементов и требует явной реализации Fluent Interface (return self).

# 1. Создание виртуального окружения
# python -m venv venv

# 1.5 Если не отработал пункт 2 под Windows
# PowerShell: Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 2. Активация (Для Windows)
# venv\Scripts\activate
# 2. Активация (Для macOS/Linux)
# source venv/bin/activate

# 3. Установка зависимостей
# pip install -r requirements.txt

# 4. Запуск всех тестов
# pytest -v test_text_box.py

# 4. Запуск конкретного параметризованного метода (TestSuite)
# pytest -v test_text_box.py::test_empty_form_submission

# 4. Запуск конкретного тест-кейса из параметризованного набора
# pytest test_text_box.py::test_positive_form_submission[standard] -v


@dataclass
class TextBoxFormData:
    name: str
    email: str
    cur_addr: str
    perm_addr: str


def as_expected_output(form_data: TextBoxFormData) -> dict:
    # Страница обрезает пробелы по краям значений при отправке формы
    return {field: value.strip() for field, value in asdict(form_data).items()}


# --- 1. Позитивные сценарии (Валидные данные) ---
@pytest.mark.smoke
@pytest.mark.parametrize(
    "form_data",
    [
        TextBoxFormData("John Doe", "john@example.com", "123 Elm St", "456 Oak St"),
        TextBoxFormData(
            "Иван Иванов", "ivan@mail.ru", "ул. Ленина, д. 1", "ул. Пушкина, д. 2"
        ),
        TextBoxFormData("A", "a@b.cc", "B", "C"),
        TextBoxFormData(
            "Name-With Dash", "dash@email.co.uk", "Addr 1/2", "Addr 3 & 4"
        ),
        TextBoxFormData(
            "   John   ", "spaces@test.com", "  Street 1  ", "  Street 2  "
        ),
    ],
    ids=["standard", "cyrillic", "min_length", "special_chars", "spaces"],
)
def test_positive_form_submission(text_box_page, form_data):
    # Fluent Interface: open() -> fill_form() -> submit() -> get_output_data()
    output = (
        text_box_page.open()
        .fill_form(**asdict(form_data))
        .submit()
        .get_output_data()
    )

    assert output is not None, "Блок с результатами не отобразился"
    assert output == as_expected_output(form_data), (
        f"Ожидались данные {as_expected_output(form_data)}, получены {output}"
    )


# --- 2. Частичное заполнение обязательных/необязательных полей ---
@pytest.mark.parametrize(
    "form_data",
    [
        TextBoxFormData("Only Name", "", "", ""),
        TextBoxFormData("", "only@email.com", "", ""),
        TextBoxFormData("", "", "Only Current Address", ""),
        TextBoxFormData("", "", "", "Only Permanent Address"),
        TextBoxFormData("Name & Email", "name_email@test.com", "", ""),
    ],
    ids=[
        "only_name",
        "only_email",
        "only_current_address",
        "only_permanent_address",
        "name_and_email",
    ],
)
def test_partial_form_submission(text_box_page, form_data):
    output = (
        text_box_page.open()
        .fill_form(**asdict(form_data))
        .submit()
        .get_output_data()
    )

    assert output is not None, "Форма должна отправляться при частичном заполнении"
    assert output == as_expected_output(form_data), (
        f"Ожидались данные {as_expected_output(form_data)}, получены {output}"
    )


# --- 3. Негативные сценарии (Невалидный Email) ---
@pytest.mark.negative
@pytest.mark.parametrize(
    "invalid_email",
    [
        "plainaddress",          # Нет собаки и домена
        "@no-local-part.com",    # Нет имени пользователя
        "john@@example.com",     # Две собаки
        "john@example..com",     # Две точки подряд
    ],
    ids=["no-at", "no-local-part", "double-at", "double-dot"],
)
def test_invalid_email_validation(text_box_page, invalid_email):
    page = text_box_page.open()
    page.fill_form(name="Test", email=invalid_email).submit()

    # Ожидаем, что блок вывода не появился ИЛИ поле подсвечено ошибкой
    output = page.get_output_data()

    assert output is None or page.is_email_error_present(), (
        f"Email '{invalid_email}' не должен быть принят системой"
    )


# Примечание: браузерная HTML5-валидация input[type=email] допускает домен без
# точки. Для строгой проверки e-mail нужна дополнительная валидация на стороне
# приложения, поэтому фиксируем текущее поведение через xfail.
@pytest.mark.negative
@pytest.mark.xfail(
    reason=(
        "HTML5-валидация input[type=email] допускает домен без точки "
        "(john.doe@com, john@missing-dot)"
    )
)
@pytest.mark.parametrize(
    "html5_valid_email",
    [
        "john.doe@com",          # Нет доменной зоны верхнего уровня
        "john@missing-dot",      # Нет точки в домене
    ],
    ids=["domain-without-dot", "domain-with-hyphen-without-dot"],
)
def test_invalid_email_without_dot(text_box_page, html5_valid_email):
    page = text_box_page.open()
    page.fill_form(name="Test", email=html5_valid_email).submit()

    output = page.get_output_data()

    assert output is None or page.is_email_error_present(), (
        f"Email '{html5_valid_email}' не должен быть принят системой"
    )


# --- 4. Граничные значения и нагрузка на длину полей (Длинные строки) ---
@pytest.mark.boundary
def test_long_input_fields(text_box_page, long_input_data):
    field_name, long_string = long_input_data

    page = text_box_page.open()
    page.fill_form(**{field_name: long_string}).submit()
    output = page.get_output_data()

    expected = {"name": "", "email": "", "cur_addr": "", "perm_addr": ""}
    expected[field_name] = long_string.strip()

    assert output is not None, (
        f"Форма не справилась с длинной строкой в поле {field_name}"
    )
    assert output == expected, (
        f"Данные в поле {field_name} были изменены или потеряны"
    )


# --- 5. Безопасность и спец-инъекции (XSS, SQLi, Эмодзи) ---
@pytest.mark.security
@pytest.mark.parametrize(
    "security_payload",
    [
        "1' OR '1'='1",                                  # Базовая SQL-инъекция
        ":):):):))))::;)",                               # Суррогатные пары (Эмодзи)
    ],
    ids=["sql_injection", "emoji_like"],
)
def test_security_and_special_inputs(text_box_page, security_payload):
    page = text_box_page.open()
    # Заполняем поля потенциально опасным контентом
    page.fill_form(
        name=security_payload,
        cur_addr=security_payload,
        perm_addr=security_payload,
    ).submit()
    output = page.get_output_data()

    assert output is not None, "Форма упала при вводе спецсимволов/инъекций"
    # Текст должен отобразиться строго как строка, а не выполниться кодом
    assert output == {
        "name": security_payload,
        "email": "",
        "cur_addr": security_payload,
        "perm_addr": security_payload,
    }


# Нашли баг страницы: значения подставляются в #output через innerHTML без
# экранирования, поэтому HTML-теги интерпретируются браузером, а не выводятся
# текстом.
@pytest.mark.security
@pytest.mark.xfail(
    reason="Баг страницы: вывод вставляется через innerHTML, HTML-теги не экранируются"
)
@pytest.mark.parametrize(
    "html_payload",
    [
        "<script>alert('xss')</script>",                 # Базовый XSS скрипт
        "<div>HTML injection</div>",                     # Теги верстки
    ],
    ids=["script_injection", "html_injection"],
)
def test_html_injection_is_not_interpreted(text_box_page, html_payload):
    page = text_box_page.open()
    page.fill_form(
        name=html_payload,
        cur_addr=html_payload,
        perm_addr=html_payload,
    ).submit()
    output = page.get_output_data()

    assert output is not None, "Форма упала при вводе HTML-инъекции"
    assert output == {
        "name": html_payload,
        "email": "",
        "cur_addr": html_payload,
        "perm_addr": html_payload,
    }, f"HTML-payload '{html_payload}' был интерпретирован браузером"


# --- 6. Пустая форма ---
@pytest.mark.smoke
def test_empty_form_submission(text_box_page):
    page = text_box_page.open()
    page.submit()
    output = page.get_output_data()

    assert output == {"name": "", "email": "", "cur_addr": "", "perm_addr": ""}, (
        "Пустая форма должна отправляться и выводить пустые значения"
    )
