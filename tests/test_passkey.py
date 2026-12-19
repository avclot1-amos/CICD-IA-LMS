"""Run after ci.sh passkey switches the lab to mandatory passkeys. Virtual FIDO2 is lab-only."""
import os,re,subprocess
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.virtual_authenticator import VirtualAuthenticatorOptions

def test_password_pending_then_uv_passkey():
    out=subprocess.check_output(['docker','compose','exec','-T','app','php','scripts/enrol-token.php','manager@example.test'],text=True)
    token=out.strip().split()[-1]
    o=webdriver.ChromeOptions();o.add_argument('--headless=new');o.add_argument('--unsafely-treat-insecure-origin-as-secure=http://app')
    d=webdriver.Remote(command_executor='http://localhost:4444',options=o)
    try:
        options=VirtualAuthenticatorOptions(protocol='ctap2',transport='internal',has_resident_key=True,has_user_verification=True,is_user_verified=True)
        d.add_virtual_authenticator(options);wait=WebDriverWait(d,20)
        def password_step():
            d.get('http://app/Cn7000_lms/');wait.until(lambda x:'+' in x.find_element(By.ID,'captchaLabel').text)
            d.find_element(By.NAME,'email').send_keys('manager@example.test');d.find_element(By.NAME,'password').send_keys(os.environ['SEED_PASSWORD'])
            a,b=map(int,re.findall(r'\d+',d.find_element(By.ID,'captchaLabel').text));d.find_element(By.NAME,'captcha').send_keys(str(a+b));d.find_element(By.CSS_SELECTOR,'#loginForm button').click();wait.until(EC.visibility_of_element_located((By.ID,'keyBox')))
            assert not d.find_element(By.ID,'dashboard').is_displayed()
        password_step();d.find_element(By.ID,'bootstrap').send_keys(token);d.find_element(By.ID,'passkey').click();wait.until(EC.visibility_of_element_located((By.ID,'dashboard')))
        d.find_element(By.ID,'logout').click();wait.until(EC.visibility_of_element_located((By.ID,'loginForm')))
        password_step();d.find_element(By.ID,'passkey').click();wait.until(EC.visibility_of_element_located((By.ID,'dashboard')))
        assert 'manager' in d.find_element(By.ID,'who').text
    finally:d.quit()
