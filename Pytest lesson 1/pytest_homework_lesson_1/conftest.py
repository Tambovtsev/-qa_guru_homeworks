import time

import pytest
from selenium import webdriver

from text_box_page import TextBoxPage


@pytest.fixture(scope="function")
def driver():
    driver = webdriver.Chrome()
    driver.maximize_window()
    driver.implicitly_wait(5)
    yield driver
    driver.quit()


@pytest.fixture(scope="function")
def text_box_page(driver):
    return TextBoxPage(driver)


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
