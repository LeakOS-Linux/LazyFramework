#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import time
import random
import string
import os
from pathlib import Path
from datetime import datetime

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.common.exceptions import NoAlertPresentException, TimeoutException
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
except ImportError:
    print("[!] Selenium belum terinstall. Jalankan: pip install selenium")
    raise

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich import box
    console = Console()
except ImportError:
    console = None

MODULE_INFO = {
    "name": "Advanced XSS Tester v5.1 - Full Selenium (GET & POST)",
    "description": "XSS Tester dengan Selenium: Support GET & POST Form, Auto Field Detection, Auto Submit, Alert Detection + Screenshot",
    "author": "LazyFramework",
    "platform": "web",
    "arch": "multi",
    "rank": "Excellent",
    "dependencies": ["selenium"]
}

OPTIONS = {
    "URL": {
        "default": "http://testphp.vulnweb.com/search.php?test=1",
        "description": "Target URL (bisa halaman form POST atau GET)",
        "required": True
    },
    "PARAM": {
        "default": "auto",
        "description": "Field name ('auto' = deteksi semua input field otomatis)",
        "required": True
    },
    "MAX_PAYLOADS": {
        "default": "80",
        "description": "Jumlah maksimal payload yang di-test per field",
        "required": False
    },
    "DELAY": {
        "default": "1.5",
        "description": "Delay antar payload (detik) - disarankan 1.2 - 2.0 untuk POST",
        "required": False
    },
    "HEADLESS": {
        "default": "false",
        "description": "true = tanpa tampilan browser",
        "required": False
    },
    "OUTPUT_FILE": {
        "default": "xss_selenium_results.txt",
        "description": "File hasil testing",
        "required": False
    }
}

def generate_probe():
    return "xssprobe" + ''.join(random.choices(string.ascii_letters + string.digits, k=10))

def get_all_input_fields(driver):
    fields = []
    try:
        for tag in ["input", "textarea", "select"]:
            elements = driver.find_elements(By.TAG_NAME, tag)
            for el in elements:
                if not el.is_displayed() or not el.is_enabled():
                    continue
                name = el.get_attribute("name") or el.get_attribute("id") or el.get_attribute("placeholder")
                if name:
                    fields.append((name.strip(), el))
    except:
        pass
    return fields

def find_submit_button(driver):
    """Cari tombol Submit secara pintar"""
    keywords = ["submit", "search", "send", "login", "post", "kirim", "cari", "go", "ok"]
    try:
        # Cari button atau input type=submit
        buttons = driver.find_elements(By.TAG_NAME, "button") + driver.find_elements(By.XPATH, "//input[@type='submit']")
        for btn in buttons:
            text = (btn.text or btn.get_attribute("value") or "").lower()
            if any(k in text for k in keywords) and btn.is_displayed() and btn.is_enabled():
                return btn
    except:
        pass
    return None

def detect_alert(driver, timeout=5):
    try:
        WebDriverWait(driver, timeout).until(EC.alert_is_present())
        alert = driver.switch_to.alert
        alert_text = alert.text
        alert.accept()
        return True, alert_text
    except:
        return False, None

def take_screenshot(driver, field_name, payload_index):
    screenshot_dir = Path("xss_screenshots")
    screenshot_dir.mkdir(exist_ok=True)
    filename = screenshot_dir / f"xss_{field_name}_{payload_index}_{int(time.time())}.png"
    try:
        driver.save_screenshot(str(filename))
        return str(filename)
    except:
        return None

def run(session, options):
    url = str(options.get("URL", "")).strip()
    param_input = str(options.get("PARAM", "auto")).strip().lower()
    max_payloads = int(options.get("MAX_PAYLOADS", 80))
    delay = float(options.get("DELAY", 1.5))
    headless = str(options.get("HEADLESS", "false")).lower() == "true"
    output_file = str(options.get("OUTPUT_FILE", "xss_selenium_results.txt"))

    print(f"[+] Target URL     : {url}")
    print(f"[+] Detection      : Selenium Full Browser Automation (Support GET & POST)")
    print(f"[+] Max Payloads   : {max_payloads}")
    print(f"[+] Delay          : {delay}s\n")

    # Load payloads
    base_dir = Path(__file__).resolve().parents[3]
    xss_file = base_dir / "xss.txt"
    if not xss_file.exists():
        print("[!] xss.txt tidak ditemukan!")
        return "ERROR: xss.txt not found"

    with open(xss_file, "r", encoding="utf-8", errors="ignore") as f:
        payloads = [line.strip() for line in f if line.strip() and not line.strip().startswith("#") and len(line.strip()) > 5]

    print(f"[+] Loaded {len(payloads)} XSS payloads\n")

    # Setup Selenium
    chrome_options = Options()
    if headless:
        chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("--window-size=1920,1080")

    driver = webdriver.Chrome(options=chrome_options)
    vulnerable = []
    tested = 0

    try:
        driver.get(url)
        time.sleep(3)

        if param_input == "auto":
            fields = get_all_input_fields(driver)
            print(f"[+] Auto detected {len(fields)} input field(s)")
        else:
            fields = []
            try:
                el = driver.find_element(By.NAME, param_input)
                fields = [(param_input, el)]
            except:
                try:
                    el = driver.find_element(By.ID, param_input)
                    fields = [(param_input, el)]
                except:
                    print(f"[!] Field '{param_input}' tidak ditemukan, fallback ke auto mode.")
                    fields = get_all_input_fields(driver)

        for field_name, element in fields:
            print(f"\n[+] Testing field → {field_name}")
            for i, payload in enumerate(payloads[:max_payloads]):
                tested += 1
                try:
                    # Isi field
                    element.clear()
                    element.send_keys(payload)

                    # Submit form
                    submit_btn = find_submit_button(driver)
                    if submit_btn:
                        submit_btn.click()
                    else:
                        element.send_keys(Keys.RETURN)

                    time.sleep(delay)

                    # Cek alert (tanda XSS berhasil)
                    alerted, alert_text = detect_alert(driver)
                    if alerted:
                        screenshot_path = take_screenshot(driver, field_name, i+1)
                        print(f"[VULN] Field '{field_name}' → XSS BERHASIL! Alert: {alert_text}")
                        vulnerable.append((field_name, payload[:130], alert_text or "Alert triggered", screenshot_path))

                except Exception as e:
                    print(f"[-] Error #{i+1}: {str(e)[:80]}")

                # Refresh halaman secara berkala
                if i % 7 == 0 and i > 0:
                    driver.get(url)
                    time.sleep(2)

    finally:
        driver.quit()

    # ==================== RICH TABLE ====================
    if console and vulnerable:
        table = Table(title="Selenium XSS Report (GET & POST)", box=box.HEAVY_HEAD, border_style="bright_red")
        table.add_column("No", style="cyan", justify="center", width=4)
        table.add_column("Field", style="yellow", width=18)
        table.add_column("Status", style="bold", justify="center", width=12)
        table.add_column("Alert", style="green", width=30)
        table.add_column("Screenshot", style="white", width=20)
        table.add_column("Payload Preview", style="white", overflow="fold")

        for idx, (field, payload, alert, ss) in enumerate(vulnerable, 1):
            ss_status = "✓ Saved" if ss else "-"
            preview = payload + "..." if len(payload) > 90 else payload
            table.add_row(str(idx), field, "[bold red]VULNERABLE[/bold red]", alert[:55], ss_status, preview)

        console.print(Panel(table, title=f"Hasil Testing - {url}", border_style="bright_blue"))

    if console:
        summary = f"""
[bold]Target[/bold]          : {url}
[bold]Tested Payloads[/bold] : {tested}
[bold]Vulnerable[/bold]     : [bold red]{len(vulnerable)}[/bold red]
[bold]Method[/bold]         : Real Browser + Auto Submit (Support GET & POST)
        """
        console.print(Panel(summary.strip(), title="Summary", border_style="bright_cyan"))

    # Save result
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(f"Selenium XSS Report (GET & POST) - {datetime.now()}\n")
        f.write(f"URL        : {url}\n")
        f.write(f"Tested     : {tested}\n")
        f.write(f"Vulnerable : {len(vulnerable)}\n\n")
        for idx, (fld, pay, alt, ss) in enumerate(vulnerable, 1):
            f.write(f"{idx:3d}. [{fld}] {pay} → Alert: {alt}\n")
            if ss:
                f.write(f"     Screenshot: {ss}\n")

    print(f"\n[+] Hasil disimpan ke → {output_file}")
    print(f"[+] Screenshot folder : xss_screenshots/")

    if vulnerable:
        print(f"[!] Ditemukan {len(vulnerable)} kasus XSS yang berhasil dieksekusi!")
    else:
        print("[*] Tidak ditemukan XSS yang memicu alert.")

    return f"Selenium XSS v5.1 selesai - {len(vulnerable)} vulnerable finding(s)"
