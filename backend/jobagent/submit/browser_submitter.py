"""
Browser-based submitter using Playwright.
Used when API submission is not available.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Optional

import structlog

from jobagent.config import get_settings
from jobagent.submit.base import BaseSubmitter, SubmitResponse, SubmitResult

log = structlog.get_logger()


class BrowserSubmitter(BaseSubmitter):
    """Submits applications by filling web forms via Playwright."""

    async def submit(
        self,
        apply_url: str,
        field_data: dict[str, Any],
        resume_path: Optional[Path] = None,
    ) -> SubmitResponse:
        try:
            from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
        except ImportError:
            return SubmitResponse(
                result=SubmitResult.NEEDS_REVIEW,
                submit_method="browser",
                request_data={"url": apply_url},
                response_data={},
                error_message="Playwright not available",
            )

        settings = get_settings()
        screenshot_path: Optional[Path] = None

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = await context.new_page()

            try:
                await page.goto(apply_url, wait_until="networkidle", timeout=30000)

                # Check for CAPTCHA
                captcha_indicators = ["captcha", "recaptcha", "hcaptcha", "cf-challenge"]
                page_content = await page.content()
                if any(ind in page_content.lower() for ind in captcha_indicators):
                    log.warning("browser_submit.captcha_detected", url=apply_url)
                    screenshot_path = await self._take_screenshot(page, settings)
                    return SubmitResponse(
                        result=SubmitResult.CAPTCHA,
                        submit_method="browser",
                        request_data={"url": apply_url},
                        response_data={},
                        error_message="CAPTCHA detected",
                        screenshot_path=screenshot_path,
                    )

                # Fill common fields
                field_selectors = {
                    "first_name": ['input[name*="first"]', 'input[id*="first"]', 'input[placeholder*="First"]'],
                    "last_name": ['input[name*="last"]', 'input[id*="last"]', 'input[placeholder*="Last"]'],
                    "email": ['input[type="email"]', 'input[name*="email"]', 'input[id*="email"]'],
                    "phone": ['input[type="tel"]', 'input[name*="phone"]', 'input[id*="phone"]'],
                    "cover_letter": ['textarea[name*="cover"]', 'textarea[id*="cover"]'],
                }

                for field_name, selectors in field_selectors.items():
                    value = field_data.get(field_name, "")
                    if not value:
                        continue
                    for selector in selectors:
                        try:
                            elem = page.locator(selector).first
                            if await elem.count() > 0:
                                await elem.fill(str(value))
                                break
                        except Exception:
                            continue

                # Upload resume if available
                if resume_path and resume_path.exists():
                    file_inputs = ['input[type="file"]', 'input[name*="resume"]', 'input[accept*="pdf"]']
                    for selector in file_inputs:
                        try:
                            elem = page.locator(selector).first
                            if await elem.count() > 0:
                                await elem.set_input_files(str(resume_path))
                                break
                        except Exception:
                            continue

                # Try to submit the form
                submit_selectors = [
                    'button[type="submit"]',
                    'input[type="submit"]',
                    'button:has-text("Submit")',
                    'button:has-text("Apply")',
                    'button:has-text("Send")',
                ]
                submitted = False
                for selector in submit_selectors:
                    try:
                        btn = page.locator(selector).first
                        if await btn.count() > 0:
                            await btn.click()
                            await page.wait_for_load_state("networkidle", timeout=15000)
                            submitted = True
                            break
                    except (PlaywrightTimeout, Exception):
                        continue

                screenshot_path = await self._take_screenshot(page, settings)

                if submitted:
                    log.info("browser_submit.submitted", url=apply_url)
                    return SubmitResponse(
                        result=SubmitResult.SUBMITTED,
                        submit_method="browser",
                        request_data={"url": apply_url, "fields_filled": list(field_data.keys())},
                        response_data={"final_url": page.url},
                        screenshot_path=screenshot_path,
                    )
                else:
                    return SubmitResponse(
                        result=SubmitResult.NEEDS_REVIEW,
                        submit_method="browser",
                        request_data={"url": apply_url},
                        response_data={},
                        error_message="Could not locate submit button",
                        screenshot_path=screenshot_path,
                    )

            except PlaywrightTimeout:
                screenshot_path = await self._take_screenshot(page, settings)
                return SubmitResponse(
                    result=SubmitResult.FAILED,
                    submit_method="browser",
                    request_data={"url": apply_url},
                    response_data={},
                    error_message="Page load timeout",
                    screenshot_path=screenshot_path,
                )
            except Exception as e:
                log.error("browser_submit.exception", url=apply_url, error=str(e))
                return SubmitResponse(
                    result=SubmitResult.FAILED,
                    submit_method="browser",
                    request_data={"url": apply_url},
                    response_data={},
                    error_message=str(e),
                )
            finally:
                await browser.close()

    @staticmethod
    async def _take_screenshot(page, settings) -> Optional[Path]:
        try:
            screenshot_dir = settings.file_store_path / "screenshots"
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            path = screenshot_dir / f"submit_{uuid.uuid4().hex[:8]}.png"
            await page.screenshot(path=str(path))
            return path
        except Exception:
            return None
