import json
from dataclasses import asdict, dataclass

import allure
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
# pytest -v --headless true --window-size 1280x720 --env staging test_text_box.py

# 5. Генерация и просмотр отчёта Allure
# allure serve allure-results

# 6. Запуск конкретного параметризованного метода (TestSuite)
# pytest -v test_text_box.py::test_empty_form_submission

# 7. Запуск конкретного тест-кейса из параметризованного набора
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


def generate_form_data_id(form_data) -> str:
    # Генератор читаемых ids для dataclass-объектов
    if isinstance(form_data, TextBoxFormData):
        filled_fields = [
            field for field, value in asdict(form_data).items() if value
        ]
        return "_and_".join(filled_fields) if filled_fields else "empty"
    return str(form_data)


def attach_json(name: str, data) -> None:
    allure.attach(
        json.dumps(data, ensure_ascii=False, indent=2),
        name=name,
        attachment_type=allure.attachment_type.JSON,
    )


# --- 1. Позитивные сценарии (Валидные данные) ---
@allure.epic("One Page Form")
@allure.feature("Text Box")
@allure.story("Позитивные сценарии")
@allure.title("Успешная отправка формы с валидными данными")
@allure.description(
    "Проверяет, что введённые данные отображаются в блоке результата "
    "без изменений (с обрезкой пробелов по краям)."
)
@allure.severity(allure.severity_level.CRITICAL)
@allure.tag("web", "smoke")
@allure.label("owner", "qa_guru_homework")
@allure.testcase("TEXT-BOX-001", "Позитивный сценарий формы Text Box")
@pytest.mark.smoke
@pytest.mark.parametrize(
    "prepared_form_data",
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
    indirect=True,
)
def test_positive_form_submission(text_box_page, prepared_form_data):
    form_data = prepared_form_data
    expected = as_expected_output(form_data)

    with allure.step("Открыть форму, заполнить поля и отправить"):
        # Fluent Interface: open() -> fill_form() -> submit() -> get_output_data()
        output = (
            text_box_page.open()
            .fill_form(**asdict(form_data))
            .submit()
            .get_output_data()
        )

    with allure.step("Прикрепить ожидаемые и фактические данные"):
        attach_json("Введённые данные", asdict(form_data))
        attach_json("Ожидаемый результат", expected)
        attach_json("Фактический результат", output)

    with allure.step("Проверить данные в блоке результата"):
        assert output is not None, "Блок с результатами не отобразился"
        assert output == expected, (
            f"Ожидались данные {expected}, получены {output}"
        )


# --- 2. Частичное заполнение обязательных/необязательных полей ---
@allure.epic("One Page Form")
@allure.feature("Text Box")
@allure.story("Позитивные сценарии")
@allure.title("Частичное заполнение формы")
@allure.description(
    "Проверяет отправку формы, когда заполнена только часть полей."
)
@allure.severity(allure.severity_level.NORMAL)
@allure.tag("web")
@pytest.mark.parametrize(
    "form_data",
    [
        TextBoxFormData("Only Name", "", "", ""),
        TextBoxFormData("", "only@email.com", "", ""),
        TextBoxFormData("", "", "Only Current Address", ""),
        TextBoxFormData("", "", "", "Only Permanent Address"),
        TextBoxFormData("Name & Email", "name_email@test.com", "", ""),
    ],
    ids=generate_form_data_id,
)
def test_partial_form_submission(text_box_page, form_data):
    expected = as_expected_output(form_data)

    with allure.step("Открыть форму, заполнить часть полей и отправить"):
        output = (
            text_box_page.open()
            .fill_form(**asdict(form_data))
            .submit()
            .get_output_data()
        )

    with allure.step("Прикрепить ожидаемые и фактические данные"):
        attach_json("Ожидаемый результат", expected)
        attach_json("Фактический результат", output)

    with allure.step("Проверить все поля результата"):
        assert output is not None, "Форма должна отправляться при частичном заполнении"
        assert output == expected, (
            f"Ожидались данные {expected}, получены {output}"
        )


# --- 3. Негативные сценарии (Невалидный Email) ---
# Примечание: браузерная HTML5-валидация input[type=email] допускает домен без
# точки. Для строгой проверки e-mail нужна дополнительная валидация на стороне
# приложения, поэтому фиксируем текущее поведение через xfail.
@allure.epic("One Page Form")
@allure.feature("Text Box")
@allure.story("Негативные сценарии")
@allure.title("Отклонение невалидного email")
@allure.description(
    "Проверяет, что форма не принимает email с некорректным форматом."
)
@allure.severity(allure.severity_level.NORMAL)
@allure.tag("web", "negative")
@allure.testcase("TEXT-BOX-002", "Невалидный email в форме Text Box")
@pytest.mark.negative
@pytest.mark.parametrize(
    "invalid_email",
    [
        pytest.param("plainaddress", id="no-at"),
        pytest.param("@no-local-part.com", id="no-local-part"),
        pytest.param(
            "john.doe@com",
            id="domain-without-dot",
            marks=pytest.mark.xfail(
                reason=(
                    "HTML5-валидация input[type=email] допускает домен без точки"
                )
            ),
        ),
        pytest.param(
            "john@missing-dot",
            id="domain-with-hyphen-without-dot",
            marks=pytest.mark.xfail(
                reason=(
                    "HTML5-валидация input[type=email] допускает домен без точки"
                )
            ),
        ),
        pytest.param("john@@example.com", id="double-at"),
        pytest.param("john@example..com", id="double-dot"),
    ],
)
def test_invalid_email_validation(text_box_page, invalid_email):
    with allure.step(f"Открыть форму и отправить email: {invalid_email}"):
        page = text_box_page.open()
        page.fill_form(name="Test", email=invalid_email).submit()
        allure.attach(
            invalid_email,
            name="Введённый email",
            attachment_type=allure.attachment_type.TEXT,
        )

    with allure.step("Проверить, что форма не приняла email"):
        # Ожидаем, что блок вывода не появился ИЛИ поле подсвечено ошибкой
        output = page.get_output_data()

        assert output is None or page.is_email_error_present(), (
            f"Email '{invalid_email}' не должен быть принят системой"
        )


# --- 4. Граничные значения и нагрузка на длину полей (Длинные строки) ---
@allure.epic("One Page Form")
@allure.feature("Text Box")
@allure.story("Граничные значения")
@allure.title("Сохранение длинных значений в полях формы")
@allure.description(
    "Проверяет, что длинные значения не обрезаются и не теряются при отправке."
)
@allure.severity(allure.severity_level.MINOR)
@allure.tag("boundary")
@pytest.mark.boundary
def test_long_input_fields(text_box_page, long_input_data):
    field_name, long_string = long_input_data

    expected = {"name": "", "email": "", "cur_addr": "", "perm_addr": ""}
    expected[field_name] = long_string.strip()

    with allure.step(f"Заполнить поле {field_name} длинной строкой"):
        page = text_box_page.open()
        page.fill_form(**{field_name: long_string}).submit()
        output = page.get_output_data()
        attach_json(
            "Параметры теста",
            {"field_name": field_name, "length": len(long_string)},
        )

    with allure.step(f"Проверить значение поля {field_name}"):
        assert output is not None, (
            f"Форма не справилась с длинной строкой в поле {field_name}"
        )
        assert output == expected, (
            f"Данные в поле {field_name} были изменены или потеряны"
        )


# --- 5. Безопасность и спец-инъекции (XSS, SQLi, Эмодзи) ---
# Нашли баг страницы: значения подставляются в #output через innerHTML без
# экранирования, поэтому HTML-теги интерпретируются браузером, а не выводятся
# текстом.
@allure.epic("One Page Form")
@allure.feature("Text Box")
@allure.story("Безопасность")
@allure.title("Обработка специальных символов и HTML-инъекций")
@allure.description(
    "Проверяет, что спецсимволы и HTML-теги выводятся как текст, а не как код."
)
@allure.severity(allure.severity_level.CRITICAL)
@allure.tag("web", "security")
@allure.label("owner", "qa_guru_homework")
@pytest.mark.security
@pytest.mark.parametrize(
    "security_payload",
    [
        pytest.param("1' OR '1'='1", id="sql_injection"),
        pytest.param(":):):):))))::;)", id="emoji_like"),
        pytest.param(
            "<script>alert('xss')</script>",
            id="script_injection",
            marks=pytest.mark.xfail(
                reason=(
                    "Баг страницы: вывод вставляется через innerHTML, "
                    "HTML-теги не экранируются"
                )
            ),
        ),
        pytest.param(
            "<div>HTML injection</div>",
            id="html_injection",
            marks=pytest.mark.xfail(
                reason=(
                    "Баг страницы: вывод вставляется через innerHTML, "
                    "HTML-теги не экранируются"
                )
            ),
        ),
    ],
)
def test_security_and_special_inputs(text_box_page, security_payload):
    with allure.step("Заполнить поля потенциально опасным контентом"):
        page = text_box_page.open()
        page.fill_form(
            name=security_payload,
            cur_addr=security_payload,
            perm_addr=security_payload,
        ).submit()
        allure.attach(
            security_payload,
            name="Тестовый payload",
            attachment_type=allure.attachment_type.TEXT,
        )
        output = page.get_output_data()

    with allure.step("Проверить, что payload выведен как обычный текст"):
        assert output is not None, "Форма упала при вводе спецсимволов/инъекций"
        assert output == {
            "name": security_payload,
            "email": "",
            "cur_addr": security_payload,
            "perm_addr": security_payload,
        }


# --- 6. Пустая форма ---
@allure.epic("One Page Form")
@allure.feature("Text Box")
@allure.story("Граничные значения")
@allure.title("Отправка пустой формы")
@allure.severity(allure.severity_level.NORMAL)
@allure.tag("web")
@pytest.mark.smoke
def test_empty_form_submission(text_box_page):
    with allure.step("Открыть форму и нажать Submit без данных"):
        page = text_box_page.open()
        page.submit()
        output = page.get_output_data()

    with allure.step("Проверить пустые значения в блоке результата"):
        attach_json("Фактический результат", output)
        assert output == {
            "name": "",
            "email": "",
            "cur_addr": "",
            "perm_addr": "",
        }, "Пустая форма должна отправляться и выводить пустые значения"


# --- 7. Динамическая параметризация через pytest_generate_tests ---
@allure.epic("One Page Form")
@allure.feature("Text Box")
@allure.story("Динамические сценарии")
@allure.title("Динамический сценарий заполнения формы")
@allure.severity(allure.severity_level.NORMAL)
@allure.tag("web")
def test_dynamic_execution(text_box_page, dynamic_form_scenario):
    scenario_id = dynamic_form_scenario["id"]
    fields = dynamic_form_scenario["fields"]

    allure.dynamic.title(f"Динамический сценарий: {scenario_id}")
    allure.dynamic.tag("dynamic")
    allure.dynamic.parameter("scenario_id", scenario_id)
    allure.dynamic.link(
        "https://qa-guru.github.io/one-page-form/text-box.html",
        name="Тестируемая форма",
    )

    expected = {"name": "", "email": "", "cur_addr": "", "perm_addr": ""}
    expected.update(fields)

    with allure.step(f"Открыть форму и заполнить сценарий {scenario_id}"):
        output = (
            text_box_page.open()
            .fill_form(**fields)
            .submit()
            .get_output_data()
        )

    with allure.step("Проверить результат динамического сценария"):
        attach_json("Ожидаемый результат", expected)
        attach_json("Фактический результат", output)
        assert output is not None, "Блок с результатами не отобразился"
        assert output == expected, f"Ожидались данные {expected}, получены {output}"


# --- 8. Комбинаторная параметризация: поле * пробелы по краям ---
FIELD_VALUES = {
    "name": "Иван Иванов",
    "email": "matrix@example.com",
    "cur_addr": "Matrix current address",
    "perm_addr": "Matrix permanent address",
}


@allure.epic("One Page Form")
@allure.feature("Text Box")
@allure.story("Комбинаторные сценарии")
@allure.title("Обрезка пробелов по краям значения поля")
@allure.severity(allure.severity_level.MINOR)
@allure.tag("web", "matrix")
@pytest.mark.parametrize(
    "field_name",
    ["name", "email", "cur_addr", "perm_addr"],
    ids=["name", "email", "cur_addr", "perm_addr"],
)
@pytest.mark.parametrize("with_spaces", [False, True], ids=["plain", "spaces"])
def test_fields_trim_matrix(text_box_page, field_name, with_spaces):
    value = FIELD_VALUES[field_name]
    raw_value = f"  {value}  " if with_spaces else value

    expected = {"name": "", "email": "", "cur_addr": "", "perm_addr": ""}
    expected[field_name] = value

    with allure.step(f"Заполнить поле {field_name} значением: {raw_value!r}"):
        output = (
            text_box_page.open()
            .fill_form(**{field_name: raw_value})
            .submit()
            .get_output_data()
        )

    with allure.step("Проверить обрезку пробелов и остальные поля"):
        attach_json("Ожидаемый результат", expected)
        attach_json("Фактический результат", output)
        assert output is not None, "Блок с результатами не отобразился"
        assert output == expected, (
            f"Значение поля {field_name} не совпало: {output}"
        )


# --- 9. Проверка CLI-опции --env и pytest_configure ---
@allure.epic("Окружение и конфигурация")
@allure.feature("CLI-опции")
@allure.story("Параметры запуска")
@allure.title("Проверка CLI-опции --env и pytest_configure")
@allure.description(
    "Проверяет, что значение --env доступно тесту и сохраняется в config.env."
)
@allure.severity(allure.severity_level.MINOR)
@allure.tag("cli")
@allure.link("https://docs.pytest.org/", name="pytest")
@pytest.mark.smoke
def test_environment_option(request):
    current_env = request.config.getoption("--env")
    allure.dynamic.parameter("env", current_env)
    print(f"requested_env = {current_env}")

    with allure.step("Проверить допустимое значение окружения"):
        assert current_env in ["dev", "staging", "prod"]
        assert request.config.env == current_env
