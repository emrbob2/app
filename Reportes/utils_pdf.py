# Reportes/utils_pdf.py
from playwright.sync_api import sync_playwright

def html_to_pdf_bytes(html_str: str, base_url: str) -> bytes:
    # base_url permite resolver /static/... y <img src="relativo">
    with sync_playwright() as p:
        browser = p.chromium.launch()  # headless por defecto
        page = browser.new_page(base_url=base_url)
        page.set_content(html_str, wait_until="load")
        pdf = page.pdf(format="A4", print_background=True)
        browser.close()
        return pdf
