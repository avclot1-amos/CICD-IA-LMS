import os,re
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
@pytest.mark.parametrize('width,height',[(1440,1000),(390,844)])
def test_responsive_login_and_xss(width,height):
    o=webdriver.ChromeOptions();o.add_argument('--headless=new')
    d=webdriver.Remote(command_executor='http://localhost:4444',options=o)
    try:
        d.set_window_size(width,height);d.get('http://app/Cn7000_lms/')
        wait=WebDriverWait(d,20);wait.until(lambda x:'+' in x.find_element(By.ID,'captchaLabel').text)
        d.find_element(By.NAME,'email').send_keys('auditor@example.test');d.find_element(By.NAME,'password').send_keys(os.environ['SEED_PASSWORD'])
        a,b=map(int,re.findall(r'\d+',d.find_element(By.ID,'captchaLabel').text));d.find_element(By.NAME,'captcha').send_keys(str(a+b));d.find_element(By.CSS_SELECTOR,'#loginForm button').click()
        wait.until(EC.visibility_of_element_located((By.ID,'dashboard')))
        assert 'auditor' in d.find_element(By.ID,'who').text
        assert not d.find_elements(By.CSS_SELECTOR,'#findings img')
        assert '<img' in d.find_element(By.ID,'findings').text
        assert d.execute_script('return document.documentElement.scrollWidth <= window.innerWidth')
        d.find_element(By.ID,'theme').click();assert 'dark' in d.find_element(By.TAG_NAME,'body').get_attribute('class')
        d.save_screenshot(f'reports/ui-{width}.png')
    finally:d.quit()
