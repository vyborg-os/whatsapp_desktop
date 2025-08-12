"""
Browser Skill - Automates web browser operations.
"""

import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import asyncio

try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

from .base_skill import BaseSkill

logger = logging.getLogger(__name__)

class BrowserSkill(BaseSkill):
    """Skill for automating web browser operations."""
    
    def __init__(self, config):
        super().__init__(config)
        self.playwright = None
        self.browser = None
        self.page = None
        self.driver = None
        
    def is_available(self) -> bool:
        """Check if browser automation is available."""
        return PLAYWRIGHT_AVAILABLE or SELENIUM_AVAILABLE
    
    def get_description(self) -> str:
        """Get description of this skill."""
        return "Automates web browsers - navigate, scrape, fill forms, download files"
    
    def get_available_actions(self) -> Dict[str, Dict[str, Any]]:
        """Get available browser actions."""
        return {
            "navigate_to": {
                "description": "Navigate to a URL",
                "params": ["url"],
                "required": ["url"]
            },
            "search_google": {
                "description": "Search on Google",
                "params": ["query", "limit"],
                "required": ["query"]
            },
            "extract_text": {
                "description": "Extract text from current page",
                "params": ["selector"],
                "required": []
            },
            "click_element": {
                "description": "Click on an element",
                "params": ["selector", "text"],
                "required": []
            },
            "fill_form": {
                "description": "Fill out a form",
                "params": ["form_data"],
                "required": ["form_data"]
            },
            "take_screenshot": {
                "description": "Take a screenshot of the page",
                "params": ["file_path"],
                "required": []
            },
            "download_file": {
                "description": "Download a file from a URL",
                "params": ["url", "file_path"],
                "required": ["url"]
            },
            "get_page_info": {
                "description": "Get information about the current page",
                "params": [],
                "required": []
            }
        }
    
    async def execute_action(self, action_name: str, params: Dict[str, Any]) -> str:
        """Execute a browser action."""
        if not self.is_available():
            return "❌ Browser automation not available"
        
        if not self._rate_limit_check():
            return "Rate limit exceeded, please wait"
        
        self.log_action(action_name, params)
        
        try:
            # Initialize browser if needed
            if not self.browser and PLAYWRIGHT_AVAILABLE:
                await self._init_playwright()
            
            if action_name == "navigate_to":
                return await self._navigate_to(params['url'])
            
            elif action_name == "search_google":
                return await self._search_google(params['query'], params.get('limit', 5))
            
            elif action_name == "extract_text":
                return await self._extract_text(params.get('selector'))
            
            elif action_name == "click_element":
                return await self._click_element(params.get('selector'), params.get('text'))
            
            elif action_name == "fill_form":
                return await self._fill_form(params['form_data'])
            
            elif action_name == "take_screenshot":
                return await self._take_screenshot(params.get('file_path'))
            
            elif action_name == "download_file":
                return await self._download_file(params['url'], params.get('file_path'))
            
            elif action_name == "get_page_info":
                return await self._get_page_info()
            
            else:
                return f"Unknown action: {action_name}"
                
        except Exception as e:
            error_msg = f"Browser action failed: {e}"
            logger.error(error_msg)
            return error_msg
    
    async def _init_playwright(self):
        """Initialize Playwright browser."""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(headless=True)
            self.page = await self.browser.new_page()
            logger.info("✅ Playwright browser initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Playwright: {e}")
            raise
    
    async def _navigate_to(self, url: str) -> str:
        """Navigate to a URL."""
        try:
            if not url.startswith(('http://', 'https://')):
                url = f"https://{url}"
            
            await self.page.goto(url)
            title = await self.page.title()
            return f"🌐 Navigated to: {title} ({url})"
            
        except Exception as e:
            return f"❌ Failed to navigate to {url}: {e}"
    
    async def _search_google(self, query: str, limit: int) -> str:
        """Search on Google."""
        try:
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            await self.page.goto(search_url)
            
            # Wait for results
            await self.page.wait_for_selector('div[data-async-context="query"]', timeout=10000)
            
            # Extract search results
            results = await self.page.query_selector_all('div.g')
            search_results = []
            
            for i, result in enumerate(results[:limit]):
                try:
                    title_elem = await result.query_selector('h3')
                    link_elem = await result.query_selector('a')
                    snippet_elem = await result.query_selector('span[data-ved]')
                    
                    if title_elem and link_elem:
                        title = await title_elem.inner_text()
                        link = await link_elem.get_attribute('href')
                        snippet = await snippet_elem.inner_text() if snippet_elem else ""
                        
                        search_results.append(f"{i+1}. {title}\n   {link}\n   {snippet[:100]}...")
                except:
                    continue
            
            if search_results:
                return f"🔍 Google search results for '{query}':\n\n" + "\n\n".join(search_results)
            else:
                return f"🔍 No results found for '{query}'"
                
        except Exception as e:
            return f"❌ Failed to search Google: {e}"
    
    async def _extract_text(self, selector: Optional[str]) -> str:
        """Extract text from current page."""
        try:
            if selector:
                element = await self.page.query_selector(selector)
                if element:
                    text = await element.inner_text()
                    return f"📄 Extracted text from '{selector}':\n{text[:1000]}..."
                else:
                    return f"❌ Element not found: {selector}"
            else:
                # Extract all text from page
                text = await self.page.inner_text('body')
                return f"📄 Page text:\n{text[:1000]}..."
                
        except Exception as e:
            return f"❌ Failed to extract text: {e}"
    
    async def _click_element(self, selector: Optional[str], text: Optional[str]) -> str:
        """Click on an element."""
        try:
            if selector:
                await self.page.click(selector)
                return f"✅ Clicked element: {selector}"
            elif text:
                # Click by text content
                await self.page.click(f'text="{text}"')
                return f"✅ Clicked element with text: {text}"
            else:
                return "❌ No selector or text provided"
                
        except Exception as e:
            return f"❌ Failed to click element: {e}"
    
    async def _fill_form(self, form_data: Dict[str, str]) -> str:
        """Fill out a form."""
        try:
            filled_fields = []
            
            for field_selector, value in form_data.items():
                try:
                    await self.page.fill(field_selector, value)
                    filled_fields.append(field_selector)
                except Exception as e:
                    logger.warning(f"Could not fill field {field_selector}: {e}")
            
            return f"✅ Filled {len(filled_fields)} form fields"
            
        except Exception as e:
            return f"❌ Failed to fill form: {e}"
    
    async def _take_screenshot(self, file_path: Optional[str]) -> str:
        """Take a screenshot of the page."""
        try:
            if not file_path:
                file_path = self.config.downloads_dir / "browser" / f"screenshot_{int(asyncio.get_event_loop().time())}.png"
                Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            await self.page.screenshot(path=file_path)
            return f"📸 Screenshot saved: {file_path}"
            
        except Exception as e:
            return f"❌ Failed to take screenshot: {e}"
    
    async def _download_file(self, url: str, file_path: Optional[str]) -> str:
        """Download a file from a URL."""
        try:
            import aiohttp
            
            if not file_path:
                filename = url.split('/')[-1] or 'download'
                file_path = self.config.downloads_dir / "browser" / filename
                Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        with open(file_path, 'wb') as f:
                            async for chunk in response.content.iter_chunked(8192):
                                f.write(chunk)
                        
                        return f"💾 Downloaded: {file_path}"
                    else:
                        return f"❌ Download failed: HTTP {response.status}"
                        
        except Exception as e:
            return f"❌ Failed to download file: {e}"
    
    async def _get_page_info(self) -> str:
        """Get information about the current page."""
        try:
            title = await self.page.title()
            url = self.page.url
            
            # Get page metrics
            try:
                metrics = await self.page.evaluate("""
                    () => ({
                        title: document.title,
                        url: window.location.href,
                        links: document.links.length,
                        images: document.images.length,
                        forms: document.forms.length
                    })
                """)
                
                info = f"""📄 Page Information:
Title: {title}
URL: {url}
Links: {metrics.get('links', 0)}
Images: {metrics.get('images', 0)}
Forms: {metrics.get('forms', 0)}"""
                
                return info
            except:
                return f"📄 Page: {title} ({url})"
                
        except Exception as e:
            return f"❌ Failed to get page info: {e}"
    
    async def shutdown(self):
        """Shutdown browser."""
        try:
            if self.page:
                await self.page.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
        except Exception as e:
            logger.warning(f"Browser shutdown warning: {e}")
