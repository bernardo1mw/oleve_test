import asyncio
import random
import hashlib
from typing import Dict, Any, List, Set
from playwright.async_api import async_playwright, Browser, Page
from app.executors.base import StageExecutor
from app.core.config import settings

class ScrapingExecutor(StageExecutor):
    """Executor para scraping de imagens do Pinterest"""
    
    def get_stage_name(self) -> str:
        return "scraping"
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt_text = context.get("prompt_text", "")
        cookies = context.get("pinterest_cookies", [])
        
        # Check if headless mode is enabled via environment variable
        headless_mode = getattr(settings, 'PLAYWRIGHT_HEADLESS', True)
        if hasattr(settings, 'PLAYWRIGHT_HEADLESS'):
            headless_mode = settings.PLAYWRIGHT_HEADLESS
        
        self.add_log(f"Starting Pinterest scraping for: {prompt_text} (headless={headless_mode})", level="info")
        
        async with async_playwright() as p:
            browser_args = [
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-accelerated-2d-canvas",
                "--no-first-run",
                "--no-zygote"
            ]
            
            # Only add --disable-gpu in headless mode
            if headless_mode:
                browser_args.append("--disable-gpu")
            
            browser = await p.chromium.launch(
                headless=headless_mode,
                args=browser_args
            )
            
            try:
                page = await browser.new_page()
                await self._setup_page(page)
                
                # Restore session cookies
                if cookies:
                    await page.context.add_cookies(cookies)
                    self.add_log("Restored Pinterest session cookies", level="info")
                
                # Scrape pins
                scraped_pins = await self._scrape_pins(page, prompt_text)
                
                # Deduplicate pins
                unique_pins = self._deduplicate_pins(scraped_pins)
                
                # Store in context
                context["scraped_pins"] = unique_pins
                context["pin_count"] = len(unique_pins)
                
                self.add_log(f"Scraped {len(unique_pins)} unique pins", level="info")
                
            finally:
                await browser.close()
        
        return context
    
    async def _setup_page(self, page: Page):
        """Configura a página para scraping"""
        # Set user agent
        await page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        
        # Set viewport
        await page.set_viewport_size({"width": 1920, "height": 1080})
        
        # Add rate limiting
        await page.add_init_script("""
            const originalFetch = window.fetch;
            window.fetch = function(...args) {
                return new Promise((resolve) => {
                    setTimeout(() => {
                        originalFetch.apply(this, args).then(resolve);
                    }, Math.random() * 2000 + 1000);
                });
            };
        """)
    
    async def _scrape_pins(self, page: Page, prompt_text: str) -> List[Dict[str, Any]]:
        """Scrapa pins do Pinterest"""
        scraped_pins = []
        max_pins = 30
        
        # Generate search variations for better coverage
        search_variations = self._generate_search_variations(prompt_text)
        
        for search_term in search_variations:
            if len(scraped_pins) >= max_pins:
                break
                
            self.add_log(f"Scraping pins for: {search_term}", level="info")
            
            try:
                # Navigate to search
                search_url = f"https://www.pinterest.com/search/pins/?q={search_term.replace(' ', '%20')}"
                await page.goto(search_url)
                await self._random_delay(3, 6)
                
                # Scroll to load more pins
                await self._scroll_to_load_pins(page)
                
                # Extract pins
                pins = await self._extract_pins_from_page(page)
                
                # Add to collection
                for pin in pins:
                    if len(scraped_pins) >= max_pins:
                        break
                    scraped_pins.append(pin)
                
                self.add_log(f"Found {len(pins)} pins for '{search_term}'", level="info")
                
                # Rate limiting between searches
                await self._random_delay(5, 10)
                
            except Exception as e:
                self.add_log(f"Error scraping for '{search_term}': {str(e)}", level="error")
                continue
        
        return scraped_pins
    
    def _generate_search_variations(self, prompt_text: str) -> List[str]:
        """Gera variações de busca para melhor cobertura"""
        variations = [prompt_text]
        
        # Add variations with different word orders
        words = prompt_text.lower().split()
        if len(words) > 2:
            variations.append(" ".join(words[1:] + words[:1]))
            variations.append(" ".join(words[-1:] + words[:-1]))
        
        # Add variations with synonyms
        synonyms = {
            "boho": ["bohemian", "boho chic"],
            "minimalist": ["minimal", "simple", "clean"],
            "bedroom": ["room", "sleeping room"],
            "cozy": ["comfortable", "warm", "inviting"],
            "industrial": ["urban", "modern", "loft"]
        }
        
        for word in words:
            if word in synonyms:
                for synonym in synonyms[word][:1]:  # Limit to 1 synonym per word
                    new_variation = prompt_text.replace(word, synonym)
                    if new_variation not in variations:
                        variations.append(new_variation)
        
        return variations[:3]  # Limit to 3 variations
    
    async def _scroll_to_load_pins(self, page: Page):
        """Rola a página para carregar mais pins"""
        scroll_count = 0
        max_scrolls = 5
        
        while scroll_count < max_scrolls:
            # Scroll down
            await page.evaluate("window.scrollBy(0, 1000)")
            await self._random_delay(2, 4)
            
            # Wait for new content to load
            try:
                await page.wait_for_selector('[data-test-id="pin"]', timeout=5000)
            except:
                break
            
            scroll_count += 1
            
            # Check if we have enough pins
            pins = await page.query_selector_all('[data-test-id="pin"]')
            if len(pins) >= 20:
                break
    
    async def _extract_pins_from_page(self, page: Page) -> List[Dict[str, Any]]:
        """Extrai dados dos pins da página atual"""
        pins_data = []
        
        # Find all pin elements
        pin_elements = await page.query_selector_all('[data-test-id="pin"]')
        
        for pin_element in pin_elements:
            try:
                pin_data = await self._extract_pin_data(pin_element)
                if pin_data:
                    pins_data.append(pin_data)
            except Exception as e:
                self.add_log(f"Error extracting pin data: {str(e)}", level="warning")
                continue
        
        return pins_data
    
    async def _extract_pin_data(self, pin_element) -> Dict[str, Any]:
        """Extrai dados de um pin individual"""
        try:
            # Extract image URL
            img_element = await pin_element.query_selector('img')
            image_url = ""
            if img_element:
                image_url = await img_element.get_attribute('src') or ""
            
            # Extract pin URL
            link_element = await pin_element.query_selector('a')
            pin_url = ""
            if link_element:
                pin_url = await link_element.get_attribute('href') or ""
                if pin_url and not pin_url.startswith('http'):
                    pin_url = f"https://www.pinterest.com{pin_url}"
            
            # Extract title - try multiple selectors
            title = ""
            title_selectors = [
                '[data-test-id="pin-title"]',
                '[data-test-id="pinrep-title"]',
                'h3',
                '.pinTitle',
                '.pin-title',
                '[title]',
                'img[alt]'
            ]
            
            for selector in title_selectors:
                try:
                    title_element = await pin_element.query_selector(selector)
                    if title_element:
                        # Try text content first
                        title_text = await title_element.text_content()
                        if title_text and title_text.strip():
                            title = title_text.strip()
                            break
                        
                        # Try alt attribute for images
                        alt_text = await title_element.get_attribute('alt')
                        if alt_text and alt_text.strip():
                            title = alt_text.strip()
                            break
                        
                        # Try title attribute
                        title_attr = await title_element.get_attribute('title')
                        if title_attr and title_attr.strip():
                            title = title_attr.strip()
                            break
                except:
                    continue
            
            # Extract description - try multiple selectors
            description = ""
            desc_selectors = [
                '[data-test-id="pin-description"]',
                '[data-test-id="pinrep-description"]',
                '.pinDescription',
                '.pin-description',
                'p',
                '.description'
            ]
            
            for selector in desc_selectors:
                try:
                    desc_element = await pin_element.query_selector(selector)
                    if desc_element:
                        desc_text = await desc_element.text_content()
                        if desc_text and desc_text.strip():
                            description = desc_text.strip()
                            break
                except:
                    continue
            
            # If no title found, try to extract from image alt or use a fallback
            if not title:
                # Try to get title from image alt
                if img_element:
                    alt_text = await img_element.get_attribute('alt')
                    if alt_text and alt_text.strip():
                        title = alt_text.strip()
                    else:
                        title = "Pin sem título"
                else:
                    title = "Pin sem título"
            
            # Validate required fields
            if not image_url or not pin_url:
                return None
            
            # Debug log for extracted data
            self.add_log(f"Extracted pin: title='{title[:50]}...', desc='{description[:50]}...', url='{pin_url[:50]}...'", level="debug")
            
            return {
                "image_url": image_url,
                "pin_url": pin_url,
                "title": title,
                "description": description,
                "scraped_at": asyncio.get_event_loop().time()
            }
            
        except Exception as e:
            self.add_log(f"Error extracting pin data: {str(e)}", level="warning")
            return None
    
    def _deduplicate_pins(self, pins: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove pins duplicados baseado na URL"""
        seen_urls: Set[str] = set()
        unique_pins = []
        
        for pin in pins:
            # Create hash from URL for deduplication
            url_hash = hashlib.md5(pin["pin_url"].encode()).hexdigest()
            
            if url_hash not in seen_urls:
                seen_urls.add(url_hash)
                unique_pins.append(pin)
        
        self.add_log(f"Deduplicated {len(pins)} pins to {len(unique_pins)} unique pins", level="info")
        return unique_pins
    
    async def _random_delay(self, min_seconds: float, max_seconds: float):
        """Aplica delay aleatório para rate limiting"""
        delay = random.uniform(min_seconds, max_seconds)
        await asyncio.sleep(delay)
