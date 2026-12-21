import os
import time

import allure
import pytest
from selenium import webdriver

from text_box_page import TextBoxPage


def pytest_addoption(parser):
    parser.addoption(
        "--browser",
        default="chrome",
        help="Browser to use",
        choices=("chrome", "firefox", "msedge"),
    )
    parser.addoption(
        "--browser_version",
        default="148.0",
        help=(
            "Browser version to use. Versions 148.0 and 149.0 for Chrome, "
            "144.0 and 145.0 for msedge, 150.0 and 151.0 for Firefox"
        ),
        choices=("144.0", "145.0", "148.0", "149.0", "150.0", "151.0"),
    )
    parser.addoption(
        "--headless",
        type=str,
        default="false",
        help="Run browser in headless mode",
    )
    parser.addoption(
        "--window-size",
        default="1920x1080",
        help="Size of window to use",
        choices=("1920x1080", "2560x1440", "1280x720"),
    )
    parser.addoption(
        "--base_url",
        default=os.getenv("BASE_URL"),
        help="website url",
    )
    parser.addoption(
        "--env",
        action="store",
        default="dev",
        help="environment to run tests against: dev, staging, prod",
    )


def pytest_configure(config):
    env = config.getoption("--env")
    config.env = env
    print(f"\nЗапуск тестов в среде: {env}")


def _is_local():
    local_env = os.getenv("LOCAL")
    if local_env is not None:
        return local_env.lower() == "true"

    # Если LOCAL не задан, но нет данных для Selenoid, запускаем локальный Chrome
    return not all(
        os.getenv(name) for name in ("SELENOID_URL", "LOGIN", "PASSWORD")
    )


@pytest.fixture(scope="function")
def driver(request):
    browser = request.config.getoption("--browser")
    browser_version = request.config.getoption("--browser_version")
    headless = request.config.getoption("--headless").lower() == "true"
    window_size = request.config.getoption("--window-size")

    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless")
    options.add_argument(f"--window-size={window_size.replace('x', ',')}")

    if _is_local():
        driver = webdriver.Chrome(options=options)
    else:
        selenoid_url = os.getenv("SELENOID_URL")
        login = os.getenv("LOGIN")
        password = os.getenv("PASSWORD")
        command_executor = f"https://{login}:{password}@{selenoid_url}"

        selenoid_capabilities = {
            "browserName": browser,
            "browserVersion": browser_version,
            "selenoid:options": {
                "enableVNC": True,
                "enableVideo": True,
            },
        }
        options.capabilities.update(selenoid_capabilities)

        driver = webdriver.Remote(
            command_executor=command_executor,
            options=options,
        )

    driver.implicitly_wait(5)
    yield driver
    driver.quit()


@pytest.fixture(scope="function")
def text_box_page(driver, request):
    page = TextBoxPage(driver)
    base_url = request.config.getoption("--base_url")
    if base_url:
        page.URL = base_url
    return page


@pytest.fixture(
    params=[
        ("name", "A" * 1000),                      # Экстремально длинное имя
        ("email", f"{'b' * 64}@example.com"),      # Максимальная длина local-part
        ("cur_addr", "Current " * 200),            # Длинный адрес
        ("perm_addr", "Permanent " * 200),         # Длинный адрес
    ],
    ids=[
        "long_name",
        "max_email_local_part",
        "long_current_address",
        "long_permanent_address",
    ],
)
def long_input_data(request):
    return request.param


@pytest.fixture
def prepared_form_data(request):
    print(f"\n[Setup формы] Подготовка данных: {request.param}")
    yield request.param
    print("\n[Teardown формы] Данные формы очищены")


def pytest_generate_tests(metafunc):
    if "dynamic_form_scenario" in metafunc.fixturenames:
        scenarios = [
            {"id": "only_name", "fields": {"name": "Dynamic Name"}},
            {
                "id": "only_email",
                "fields": {"email": "dynamic@example.com"},
            },
            {
                "id": "addresses",
                "fields": {
                    "cur_addr": "Dynamic current address",
                    "perm_addr": "Dynamic permanent address",
                },
            },
        ]
        ids = [scenario["id"] for scenario in scenarios]
        metafunc.parametrize("dynamic_form_scenario", scenarios, ids=ids)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        print(f"\n[ОШИБКА] Тест {report.nodeid} провалился!")
        print(f"Причина: {call.excinfo}")

        driver = item.funcargs.get("driver")
        if driver is not None:
            try:
                allure.attach(
                    driver.get_screenshot_as_png(),
                    name="Скриншот при падении",
                    attachment_type=allure.attachment_type.PNG,
                )
                allure.attach(
                    driver.page_source,
                    name="HTML страницы при падении",
                    attachment_type=allure.attachment_type.HTML,
                )
                allure.attach(
                    f"URL: {driver.current_url}\nTitle: {driver.title}",
                    name="Страница при падении",
                    attachment_type=allure.attachment_type.TEXT,
                )
            except Exception as error:
                print(f"Не удалось прикрепить артефакты падения: {error}")


@pytest.fixture(scope="function", autouse=True)
def benchmark_and_logger(request):
    start_time = time.time()
    print(f"\n[Autouse Setup] Старт теста: {request.node.name}")

    yield

    duration = time.time() - start_time
    print(
        f"\n[Autouse Teardown] Тест {request.node.name} "
        f"завершен за {duration:.4f} сек."
    )
