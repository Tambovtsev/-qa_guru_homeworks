import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.relative_locator import locate_with

# Для работы относительных локаторов необходимо импортировать класс with_tag_name (или with_name / with_id) из модуля selenium.webdriver.support.relative_locator.

# Инициализация драйвера (например, для Chrome)
driver = webdriver.Chrome()
driver.get("https://qa-guru.github.io/one-page-form/automation-practice-form.html")
driver.maximize_window()

time.sleep(1)
# Находим label, затем поле ввода под ним
# TODO: done
full_name_label = driver.find_element(By.XPATH, "//label[text()='firstName']")
full_name_input = driver.find_element(locate_with(By.TAG_NAME, "input").to_right_of(full_name_label))
full_name_input.send_keys("Ivan")

time.sleep(1)
# Находим label, затем поле ввода под ним
# TODO: done
full_name_label = driver.find_element(By.XPATH, "//label[text()='lastName']")
full_name_input = driver.find_element(locate_with(By.TAG_NAME, "input").to_right_of(full_name_label))
full_name_input.send_keys("Ivanov")

time.sleep(1)
# Находим поле Full Name и вводим email в поле НАД кнопкой Submit (или другим элементом)
# TODO: done
submit_btn = driver.find_element(By.ID, "submit")
email_input = driver.find_element(locate_with(By.TAG_NAME, "input").above(submit_btn))
email_input.send_keys("ivan@example.com")

time.sleep(1)
# Если радиокнопки или чекбоксы стоят в ряд, можно искать левый элемент
# TODO: Fix me
second_radio = driver.find_element(By.ID, "userEmail")
first_radio = driver.find_element(locate_with(By.TAG_NAME, "input").toLeftOf(second_radio))
first_radio.click()

time.sleep(1)
# Ищем элемент справа от первого найденного радиобатона
# TODO: Fix me
first_radio = driver.find_element(By.ID, "gender-radio-1")
second_radio = driver.find_element(locate_with(By.TAG_NAME, "input").toRightOf(first_radio))
second_radio.click()

time.sleep(1)
# Поиск элемента, расположенного около определенного текста
# TODO: Fix me
label_element = driver.find_element(By.XPATH, "//label[text()='Current Address']")
address_textarea = driver.find_element(locate_with(By.TAG_NAME, "textarea").near(label_element))
address_textarea.send_keys("г. Минск, ул. Академическая")
