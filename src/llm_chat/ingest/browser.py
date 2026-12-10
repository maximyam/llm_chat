"""Selenium page rendering using the original notebook's Chrome workflow."""
from dataclasses import dataclass
import re
import time
from urllib.parse import urldefrag

from llm_chat.ingest.fetch import MAX_RESPONSE_BYTES


class BrowserFetchError(ValueError):
    """Chrome could not render a usable policy page."""


class BlockedPage(BrowserFetchError):
    """The site displayed an access restriction or human-verification page."""


@dataclass(frozen=True)
class RenderedPage:
    content: bytes
    final_url: str


def fetch_browser(
    url: str,
    allowed_urls: set[str],
    *,
    headless: bool = False,
    timeout: float = 30,
) -> RenderedPage:
    """Render a page, wait for main content and always close the driver.

    Selenium does not expose a reliable main-document HTTP status through this
    API. Callers must leave HTTP status/headers unknown rather than inventing 200.
    Chrome follows redirects before final URL validation; this is not a browser
    network sandbox. Only the approved final document is returned for storage.
    """
    try:
        from selenium import webdriver
        from selenium.common.exceptions import WebDriverException
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
    except ImportError as exc:
        raise BrowserFetchError("Install Selenium with: python -m pip install -e '.[browser]'") from exc

    allowed = {urldefrag(item)[0] for item in allowed_urls}
    if urldefrag(url)[0] not in allowed:
        raise BrowserFetchError('Requested page is not an approved source URL')

    driver = None
    challenge = re.compile(r'access denied|verify you are human|checking your browser|captcha|just a moment', re.I)

    def check_access(browser):
        title = browser.title
        body = browser.find_elements(By.TAG_NAME, 'body')
        text = body[0].text if body else ''
        # Avoid classifying an ordinary policy mentioning CAPTCHA as a challenge.
        if challenge.search(title) or (len(text) < 2000 and challenge.search(text)):
            raise BlockedPage('Site returned an access restriction or verification page')

    try:
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument('--headless=new')
        options.add_argument('--window-size=1440,1000')
        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(timeout)
        time.sleep(1)  # Respect pacing even when previous pages loaded quickly.
        driver.get(url)
        wait = WebDriverWait(driver, timeout)
        wait.until(lambda browser: browser.execute_script('return document.readyState') == 'complete')
        check_access(driver)

        def main_ready(browser):
            check_access(browser)
            return any(len(element.text.strip()) >= 100 for element in browser.find_elements(
                By.CSS_SELECTOR, 'main, [role="main"], #main-content, #maincontent'
            ))

        wait.until(main_ready)
        if urldefrag(driver.current_url)[0] not in allowed:
            raise BrowserFetchError('Final browser URL is not an approved source URL')
        content = driver.page_source.encode('utf-8')
        if len(content) > MAX_RESPONSE_BYTES:
            raise BrowserFetchError('Rendered HTML exceeds 10 MB limit')
        return RenderedPage(content=content, final_url=driver.current_url)
    except WebDriverException as exc:
        # Driver setup/navigation errors must be isolated to this source. Avoid
        # persisting browser internals or session details in the run report.
        raise BrowserFetchError(f'Chrome rendering failed ({type(exc).__name__}); check Chrome/driver installation and page availability') from exc
    finally:
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                pass  # A cleanup failure must not hide the original result/error.
