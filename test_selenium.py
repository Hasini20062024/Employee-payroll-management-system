
import ipaddress
import os
import re
import time
import hashlib
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, urljoin, urldefrag

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import (
    WebDriverException,
    TimeoutException,
    StaleElementReferenceException
)


BASE_URL = os.environ.get("PAYROLLPRO_BASE_URL", "")
REPORT_DIR = str(Path.home() / "PayrollPro_Selenium_Artifacts")
SCREENSHOT_DIR = os.path.join(REPORT_DIR, "Screenshots")
REPORT_FILE = os.path.join(REPORT_DIR, "full_functionality_report.txt")

MAX_PAGES_PER_ROLE = 100
WAIT_SECONDS = 15

results = {
    "passed": 0,
    "failed": 0,
    "warnings": 0
}

report_lines = []


def validate_base_url():
    if not BASE_URL:
        raise SystemExit(
            "PAYROLLPRO_BASE_URL is not set. Set it to the current service "
            "origin, for example https://<your-render-service>.onrender.com. "
            "No live URL is configured by default."
        )

    if BASE_URL != BASE_URL.strip():
        raise SystemExit(
            "PAYROLLPRO_BASE_URL must not contain surrounding whitespace."
        )

    try:
        parsed = urlparse(BASE_URL)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        raise SystemExit(
            "PAYROLLPRO_BASE_URL must be a valid HTTP(S) origin with a "
            "valid hostname and optional port."
        )

    if (
        parsed.scheme.lower() not in ("http", "https")
        or not parsed.netloc
        or parsed.netloc.endswith(":")
        or not is_valid_hostname(hostname)
        or (port is not None and not 1 <= port <= 65535)
        or parsed.path not in ("", "/")
        or parsed.query
        or "?" in BASE_URL
        or parsed.fragment
        or "#" in BASE_URL
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise SystemExit(
            "PAYROLLPRO_BASE_URL must be a valid HTTP(S) origin with a "
            "valid hostname and optional port, without placeholders, "
            "credentials, a path, query, or fragment."
        )

    return BASE_URL[:-1] if parsed.path == "/" else BASE_URL


def is_valid_hostname(hostname):
    if not hostname or "<" in hostname or ">" in hostname:
        return False

    normalized = hostname.lower()
    if normalized.endswith("."):
        normalized = normalized[:-1]
    if not normalized or normalized.endswith(".") or len(normalized) > 253:
        return False

    placeholder_labels = {
        "example",
        "placeholder",
        "your-domain",
        "your-host",
        "your-hostname",
        "your-render-service",
        "your-service",
        "your-subdomain",
        "yourdomain",
        "yourhost",
        "yourhostname",
        "yourservice",
        "yoururl",
        "replace-me",
        "changeme",
        "change-me",
    }
    labels = normalized.split(".")
    if any(
        label in placeholder_labels or label.startswith("your-")
        for label in labels
    ):
        return False

    try:
        ipaddress.ip_address(normalized)
        return True
    except ValueError:
        pass

    if re.fullmatch(r"[0-9.]+", normalized):
        return False

    try:
        ascii_hostname = normalized.encode("idna").decode("ascii")
    except UnicodeError:
        return False

    return len(ascii_hostname) <= 253 and all(
        1 <= len(label) <= 63
        and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?", label)
        for label in ascii_hostname.split(".")
    )


def log(message):
    print(message)
    report_lines.append(message)


def record_pass(message):
    results["passed"] += 1
    log("[PASS] " + message)


def record_fail(message):
    results["failed"] += 1
    log("[FAIL] " + message)


def record_warning(message):
    results["warnings"] += 1
    log("[WARNING] " + message)


def save_screenshot(driver, role, url):
    try:
        page_hash = hashlib.md5(
            url.encode("utf-8")
        ).hexdigest()[:8]

        filename = (
            role.lower() + "_" + page_hash + ".png"
        )

        path = os.path.join(SCREENSHOT_DIR, filename)
        driver.save_screenshot(path)

    except Exception as error:
        record_warning(
            "Screenshot could not be saved: " + str(error)
        )


def is_internal_url(url):
    try:
        parsed = urlparse(url)
        base = urlparse(BASE_URL)

        return (
            parsed.scheme in ("http", "https")
            and parsed.netloc == base.netloc
        )

    except Exception:
        return False


def clean_url(url):
    url, _ = urldefrag(url)
    return url.rstrip("/") if url.rstrip("/") else url


def should_skip_url(url):
    blocked_words = [
        "logout",
        "signout",
        "delete",
        "remove",
        "approve",
        "reject",
        "export",
        "download",
        "cancel",
        "submit"
    ]

    path = urlparse(url).path.lower()

    for word in blocked_words:
        if word in path:
            return True

    return False


def page_has_server_error(driver):
    try:
        body = driver.find_element(By.TAG_NAME, "body").text.lower()

        error_messages = [
            "404 not found",
            "500 internal server error",
            "502 bad gateway",
            "503 service unavailable",
            "application error",
            "server error",
            "something went wrong"
        ]

        for message in error_messages:
            if message in body:
                return message

        return None

    except Exception:
        return None


def inspect_page(driver, role, url):
    log("\nChecking page: " + url)

    try:
        WebDriverWait(driver, WAIT_SECONDS).until(
            lambda d: d.execute_script(
                "return document.readyState"
            ) == "complete"
        )

        time.sleep(1)

        current_url = driver.current_url
        title = driver.title.strip()

        if not title:
            record_warning(
                role + ": Page has an empty title: " + current_url
            )
        else:
            record_pass(
                role + ": Page loaded: " + title
            )

        error_message = page_has_server_error(driver)

        if error_message:
            record_fail(
                role + ": Server error on "
                + current_url + " - " + error_message
            )

        body = driver.find_element(By.TAG_NAME, "body")

        if body.is_displayed():
            record_pass(
                role + ": Page body is visible: " + current_url
            )
        else:
            record_fail(
                role + ": Page body is not visible: " + current_url
            )

        # Check visible forms.

        forms = driver.find_elements(By.TAG_NAME, "form")
        visible_forms = [
            form for form in forms
            if form.is_displayed()
        ]

        if visible_forms:
            record_pass(
                role + ": Found "
                + str(len(visible_forms))
                + " visible form(s)"
            )

        # Check input fields.

        inputs = driver.find_elements(
            By.CSS_SELECTOR,
            "input, textarea, select"
        )

        visible_inputs = [
            element for element in inputs
            if element.is_displayed()
        ]

        if visible_inputs:
            record_pass(
                role + ": Found "
                + str(len(visible_inputs))
                + " visible input/control field(s)"
            )

        for element in visible_inputs:
            try:
                field_type = (
                    element.get_attribute("type")
                    or element.tag_name
                )

                field_name = (
                    element.get_attribute("name")
                    or element.get_attribute("id")
                    or field_type
                )

                if element.is_enabled():
                    record_pass(
                        role + ": Field enabled - " + field_name
                    )
                else:
                    record_warning(
                        role + ": Disabled field - " + field_name
                    )

            except StaleElementReferenceException:
                record_warning(
                    role + ": A field changed while being inspected"
                )

        # Check buttons without clicking them.

        buttons = driver.find_elements(
            By.CSS_SELECTOR,
            "button, input[type='button'], input[type='submit']"
        )

        visible_buttons = [
            button for button in buttons
            if button.is_displayed()
        ]

        if visible_buttons:
            record_pass(
                role + ": Found "
                + str(len(visible_buttons))
                + " visible button(s)"
            )

        for button in visible_buttons:
            try:
                button_name = (
                    button.text.strip()
                    or button.get_attribute("aria-label")
                    or button.get_attribute("id")
                    or "Unnamed button"
                )

                if button.is_enabled():
                    record_pass(
                        role + ": Button enabled - " + button_name
                    )
                else:
                    record_warning(
                        role + ": Button disabled - " + button_name
                    )

            except StaleElementReferenceException:
                record_warning(
                    role + ": A button changed while being inspected"
                )

        # Check tables.

        tables = driver.find_elements(By.TAG_NAME, "table")
        visible_tables = [
            table for table in tables
            if table.is_displayed()
        ]

        if visible_tables:
            record_pass(
                role + ": Found "
                + str(len(visible_tables))
                + " visible table(s)"
            )

            for table in visible_tables:
                rows = table.find_elements(By.CSS_SELECTOR, "tr")
                log(
                    "  Table rows found: " + str(len(rows))
                )

        # Check links and collect internal navigation URLs.

        links = driver.find_elements(By.TAG_NAME, "a")
        internal_links = []

        for link in links:
            try:
                href = link.get_attribute("href")

                if not href:
                    continue

                full_url = clean_url(urljoin(current_url, href))

                if not is_internal_url(full_url):
                    continue

                if should_skip_url(full_url):
                    continue

                if full_url not in internal_links:
                    internal_links.append(full_url)

            except StaleElementReferenceException:
                continue

        record_pass(
            role + ": Found "
            + str(len(internal_links))
            + " internal navigation link(s)"
        )

        # Check images.

        images = driver.find_elements(By.TAG_NAME, "img")

        for image_element in images:
            try:
                if not image_element.is_displayed():
                    continue

                image_loaded = driver.execute_script(
                    "return arguments[0].complete "
                    "&& arguments[0].naturalWidth > 0;",
                    image_element
                )

                if image_loaded:
                    record_pass(
                        role + ": Image loaded successfully"
                    )
                else:
                    record_warning(
                        role + ": An image may be broken"
                    )

            except Exception:
                pass

        # Check browser JavaScript errors.

        try:
            browser_logs = driver.get_log("browser")

            for entry in browser_logs:
                if entry.get("level") == "SEVERE":
                    record_warning(
                        role + ": Browser JavaScript error: "
                        + entry.get("message", "Unknown error")
                    )

        except Exception:
            pass

        save_screenshot(driver, role, current_url)

        return internal_links

    except TimeoutException:
        record_fail(
            role + ": Page loading timed out: " + url
        )
        return []

    except WebDriverException as error:
        record_fail(
            role + ": Could not inspect "
            + url + " - " + str(error)
        )
        return []


def crawl_role_pages(driver, role):
    log("\n" + "=" * 65)
    log(role.upper() + " FUNCTIONALITY AND PAGE COVERAGE")
    log("=" * 65)

    start_url = clean_url(driver.current_url)

    visited = set()
    pending = [start_url]

    while pending and len(visited) < MAX_PAGES_PER_ROLE:

        url = pending.pop(0)

        if url in visited:
            continue

        if not is_internal_url(url):
            continue

        if should_skip_url(url):
            continue

        visited.add(url)

        try:
            driver.get(url)

            links = inspect_page(driver, role, url)

            for link in links:
                if link not in visited and link not in pending:
                    pending.append(link)

        except WebDriverException as error:
            record_fail(
                role + ": Navigation failed for "
                + url + " - " + str(error)
            )

    log(
        "\n" + role + " pages visited: "
        + str(len(visited))
    )

    if pending:
        record_warning(
            role + ": Page limit reached. "
            "Some discovered pages were not visited."
        )

    return visited


def check_public_pages(driver):
    log("\n" + "=" * 65)
    log("PUBLIC PAGE TESTING")
    log("=" * 65)

    public_pages = [
        BASE_URL + "/index.html",
        BASE_URL + "/company-register.html"
    ]

    for url in public_pages:
        try:
            driver.get(url)

            WebDriverWait(driver, WAIT_SECONDS).until(
                lambda d: d.execute_script(
                    "return document.readyState"
                ) == "complete"
            )

            time.sleep(1)

            if page_has_server_error(driver):
                record_fail(
                    "Public page error: " + url
                )
                continue

            if driver.title.strip():
                record_pass(
                    "Public page loaded: " + url
                )
            else:
                record_warning(
                    "Public page has no title: " + url
                )

            if url.endswith("index.html"):
                expected_ids = [
                    "loginUsername",
                    "loginPassword",
                    "loginSubmit"
                ]

                for element_id in expected_ids:
                    elements = driver.find_elements(
                        By.ID, element_id
                    )

                    if elements and elements[0].is_displayed():
                        record_pass(
                            "Login element visible: " + element_id
                        )
                    else:
                        record_fail(
                            "Login element missing: " + element_id
                        )

            if url.endswith("company-register.html"):
                forms = driver.find_elements(
                    By.TAG_NAME, "form"
                )

                inputs = driver.find_elements(
                    By.TAG_NAME, "input"
                )

                if forms:
                    record_pass(
                        "Company registration form found"
                    )
                else:
                    record_warning(
                        "No standard company registration form found"
                    )

                if inputs:
                    record_pass(
                        "Company registration inputs found: "
                        + str(len(inputs))
                    )
                else:
                    record_warning(
                        "No standard company registration inputs found"
                    )

            save_screenshot(driver, "PUBLIC", url)

        except Exception as error:
            record_fail(
                "Public page test failed: "
                + url + " - " + str(error)
            )


def manual_login(driver, role):
    log("\n" + "=" * 65)
    log("MANUAL " + role.upper() + " LOGIN")
    log("=" * 65)

    driver.get(BASE_URL + "/index.html")

    print("\nChrome is open.")
    print("Log in manually using your existing " + role + " account.")
    print("Do not share your password in this script or report.")
    input(
        "\nAfter the " + role
        + " dashboard is visible, press ENTER here..."
    )

    time.sleep(2)

    current_url = driver.current_url

    if current_url.rstrip("/") == BASE_URL.rstrip("/"):
        record_warning(
            role + ": Still on the sign-in page. "
            "Check whether login was successful."
        )
    else:
        record_pass(
            role + ": Login navigation completed: " + current_url
        )

    return current_url


def main():
    global BASE_URL
    BASE_URL = validate_base_url()
    os.makedirs(REPORT_DIR, exist_ok=True)
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)

    log("PAYROLLPRO FULL SELENIUM FUNCTIONALITY TEST")
    log("=" * 65)
    log("Date: " + str(datetime.now()))
    log("Website: " + BASE_URL)
    log("Testing mode: Read-only UI and navigation checks")
    log("Local artifacts directory: " + os.path.abspath(REPORT_DIR))
    log(
        "WARNING: Screenshots taken after login may contain sensitive "
        "employee information. Keep these artifacts private and review "
        "them before sharing."
    )
    log("=" * 65)

    print("\nSelect which account sessions to test:")
    print("1. Admin only")
    print("2. Employee only")
    print("3. Both Admin and Employee")

    choice = input("\nEnter 1, 2, or 3: ").strip()

    if choice not in ["1", "2", "3"]:
        print("Invalid selection.")
        return

    driver = None

    try:
        options = webdriver.ChromeOptions()
        options.add_argument("--start-maximized")
        options.add_argument("--disable-notifications")

        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(45)

        check_public_pages(driver)

        if choice in ["1", "3"]:
            manual_login(driver, "Admin")
            crawl_role_pages(driver, "Admin")

        if choice == "3":
            print("\nAdmin testing finished.")
            print(
                "In Chrome, log out from the Admin account. "
                "Then return to the sign-in page."
            )
            input(
                "When the sign-in page is visible, press ENTER..."
            )

        if choice in ["2", "3"]:
            manual_login(driver, "Employee")
            crawl_role_pages(driver, "Employee")

    except Exception as error:
        record_fail("Test execution error: " + str(error))

    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass

        log("\n" + "=" * 65)
        log("FINAL TEST SUMMARY")
        log("=" * 65)

        total = (
            results["passed"]
            + results["failed"]
            + results["warnings"]
        )

        log("Total checks: " + str(total))
        log("Passed: " + str(results["passed"]))
        log("Failed: " + str(results["failed"]))
        log("Warnings: " + str(results["warnings"]))

        if results["failed"] == 0:
            log("Result: NO FAILURES DETECTED IN CHECKED PAGES")
        else:
            log("Result: SOME CHECKS FAILED")

        log("=" * 65)

        with open(
            REPORT_FILE,
            "w",
            encoding="utf-8"
        ) as report:
            report.write("\n".join(report_lines))

        print("\nReport saved at:")
        print(os.path.abspath(REPORT_FILE))

        print("\nScreenshots saved in:")
        print(os.path.abspath(SCREENSHOT_DIR))


if __name__ == "__main__":
    main()