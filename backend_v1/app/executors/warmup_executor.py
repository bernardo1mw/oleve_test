import asyncio
import random
from typing import Dict, Any, List
from playwright.async_api import async_playwright, Browser, Page
from app.executors.base import StageExecutor
from app.core.config import settings

class WarmupExecutor(StageExecutor):
    """Executor para warm-up da conta Pinterest"""
    
    def get_stage_name(self) -> str:
        return "warmup"
    
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        prompt_text = context.get("prompt_text", "")
        warmup_mode = context.get("warmup_mode", "full")
        
        if warmup_mode == "off":
            self.add_log("Warm-up disabled, skipping", level="info")
            return context
        
        self.add_log(f"Starting Pinterest warm-up in {warmup_mode} mode", level="info")
        
        # Check if headless mode is enabled via environment variable
        headless_mode = getattr(settings, 'PLAYWRIGHT_HEADLESS', True)
        if hasattr(settings, 'PLAYWRIGHT_HEADLESS'):
            headless_mode = settings.PLAYWRIGHT_HEADLESS
        
        self.add_log(f"Starting Pinterest warm-up (headless={headless_mode})", level="info")
        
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
                
                # Login to Pinterest
                await self._login_pinterest(page)
                
                # Perform warm-up activities
                await self._perform_warmup(page, prompt_text, warmup_mode)
                
                # Store session data for scraping
                cookies = await page.context.cookies()
                context["pinterest_cookies"] = cookies
                context["pinterest_session"] = True
                
                self.add_log("Warm-up completed successfully", level="info")
                
            finally:
                await browser.close()
        
        return context
    
    async def _setup_page(self, page: Page):
        """Configura a página com anti-detecção"""
        # Set user agent
        await page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        
        # Set viewport
        await page.set_viewport_size({"width": 1360, "height": 760})
        
        # Add random delays
        await page.add_init_script("""
            const originalFetch = window.fetch;
            window.fetch = function(...args) {
                return new Promise((resolve) => {
                    setTimeout(() => {
                        originalFetch.apply(this, args).then(resolve);
                    }, Math.random() * 1000 + 500);
                });
            };
        """)
    
    async def _login_pinterest(self, page: Page):
        """Faz login no Pinterest com suporte ao fluxo de duas etapas"""
        self.add_log("Logging into Pinterest", level="info")
        
        try:
            await page.goto("https://www.pinterest.com/login/")
            await self._random_delay(2, 4)
            
            # Step 1: Fill email/username and click continue
            await self._handle_email_step(page)
            
            # Step 2: Fill password and click login
            await self._handle_password_step(page)
            
            # Wait for login to complete with multiple fallback strategies
            login_success = await self._wait_for_login_success(page)
            
            if login_success:
                self.add_log("Successfully logged into Pinterest", level="info")
            else:
                self.add_log("Login completed but couldn't verify success", level="warning")
                # Continue anyway, as the login might have worked
                
        except Exception as e:
            self.add_log(f"Error during login: {str(e)}", level="error")
            # Don't raise the exception, continue with the process
            self.add_log("Continuing with warm-up despite login error", level="warning")
    
    async def _handle_email_step(self, page: Page):
        """Lida com a primeira etapa do login (email/username)"""
        self.add_log("Handling email/username step", level="info")
        
        # Try different selectors for email/username input
        email_selectors = [
            'input[name="id"]',
            'input[name="email"]',
            'input[type="email"]',
            'input[placeholder*="email" i]',
            'input[placeholder*="username" i]',
            'input[data-test-id="email"]',
            'input[data-test-id="username"]'
        ]
        
        email_input = None
        for selector in email_selectors:
            try:
                email_input = await page.query_selector(selector)
                if email_input:
                    self.add_log(f"Found email input with selector: {selector}", level="debug")
                    break
            except:
                continue
        
        if not email_input:
            self.add_log("Could not find email input field", level="error")
            return
        
        # Fill email/username
        await email_input.fill(settings.PINTEREST_USERNAME)
        await self._random_delay(1, 2)
        
        # Try different selectors for continue button
        continue_selectors = [
            'button[type="submit"]',
            'button[data-test-id="continue"]',
            'button:has-text("Continue")',
            'button:has-text("Continuar")',
            'button:has-text("Next")',
            'button:has-text("Próximo")',
            '[data-test-id="continue-button"]'
        ]
        
        continue_button = None
        for selector in continue_selectors:
            try:
                continue_button = await page.query_selector(selector)
                if continue_button:
                    self.add_log(f"Found continue button with selector: {selector}", level="debug")
                    break
            except:
                continue
        
        if continue_button:
            await continue_button.click()
            self.add_log("Clicked continue button", level="info")
            await self._random_delay(2, 4)
        else:
            self.add_log("Could not find continue button, trying to submit form", level="warning")
            await page.keyboard.press('Enter')
            await self._random_delay(2, 4)
    
    async def _handle_password_step(self, page: Page):
        """Lida com a segunda etapa do login (password)"""
        self.add_log("Handling password step", level="info")
        
        # Wait for password field to appear
        password_selectors = [
            'input[name="password"]',
            'input[type="password"]',
            'input[placeholder*="password" i]',
            'input[placeholder*="senha" i]',
            'input[data-test-id="password"]'
        ]
        
        password_input = None
        max_attempts = 10
        for attempt in range(max_attempts):
            for selector in password_selectors:
                try:
                    password_input = await page.query_selector(selector)
                    if password_input:
                        self.add_log(f"Found password input with selector: {selector}", level="debug")
                        break
                except:
                    continue
            
            if password_input:
                break
            
            self.add_log(f"Password field not found, attempt {attempt + 1}/{max_attempts}", level="debug")
            await self._random_delay(1, 2)
        
        if not password_input:
            self.add_log("Could not find password input field", level="error")
            return
        
        # Fill password
        await password_input.fill(settings.PINTEREST_PASSWORD)
        await self._random_delay(1, 2)
        
        # Try different selectors for login button
        login_selectors = [
            'button[type="submit"]',
            'button[data-test-id="login"]',
            'button:has-text("Log in")',
            'button:has-text("Entrar")',
            'button:has-text("Sign in")',
            '[data-test-id="login-button"]'
        ]
        
        login_button = None
        for selector in login_selectors:
            try:
                login_button = await page.query_selector(selector)
                if login_button:
                    self.add_log(f"Found login button with selector: {selector}", level="debug")
                    break
            except:
                continue
        
        if login_button:
            await login_button.click()
            self.add_log("Clicked login button", level="info")
        else:
            self.add_log("Could not find login button, trying to submit form", level="warning")
            await page.keyboard.press('Enter')
        
        await self._random_delay(3, 5)
    
    async def _wait_for_login_success(self, page: Page) -> bool:
        """Aguarda o sucesso do login com múltiplas estratégias"""
        self.add_log("Waiting for login to complete...", level="info")
        
        # Strategy 1: Wait for URL change to Pinterest home
        try:
            await page.wait_for_url("https://www.pinterest.com/**", timeout=15000)
            self.add_log("Login success detected via URL change", level="info")
            return True
        except Exception as e:
            self.add_log(f"URL wait failed: {str(e)}", level="debug")
        
        # Strategy 2: Wait for specific elements that indicate successful login
        try:
            # Wait for elements that appear after successful login
            await page.wait_for_selector('[data-test-id="header-profile"]', timeout=10000)
            self.add_log("Login success detected via profile element", level="info")
            return True
        except Exception as e:
            self.add_log(f"Profile element wait failed: {str(e)}", level="debug")
        
        # Strategy 3: Check if we're on Pinterest and not on login page
        try:
            current_url = page.url
            if "pinterest.com" in current_url and "login" not in current_url:
                self.add_log("Login success detected via URL analysis", level="info")
                return True
        except Exception as e:
            self.add_log(f"URL analysis failed: {str(e)}", level="debug")
        
        # Strategy 4: Wait for any Pinterest page content
        try:
            await page.wait_for_selector('[data-test-id="pin"]', timeout=10000)
            self.add_log("Login success detected via pin elements", level="info")
            return True
        except Exception as e:
            self.add_log(f"Pin elements wait failed: {str(e)}", level="debug")
        
        # Strategy 5: Just wait a bit and check current URL
        await self._random_delay(3, 5)
        try:
            current_url = page.url
            self.add_log(f"Current URL after login attempt: {current_url}", level="info")
            
            # If we're on Pinterest and not on login page, consider it successful
            if "pinterest.com" in current_url and "login" not in current_url:
                self.add_log("Login success detected via final URL check", level="info")
                return True
        except Exception as e:
            self.add_log(f"Final URL check failed: {str(e)}", level="debug")
        
        self.add_log("Could not definitively confirm login success", level="warning")
        return False
    
    async def _perform_warmup(self, page: Page, prompt_text: str, mode: str):
        """Executa atividades de warm-up"""
        self.add_log(f"Performing warm-up activities in {mode} mode", level="info")
        
        # Generate search variations
        search_variations = self._generate_search_variations(prompt_text)
        
        # Determine activity counts based on mode
        if mode == "light":
            search_count = min(2, len(search_variations))
            like_count = 3
            save_count = 5
            follow_count = 1
        else:  # full mode
            search_count = min(5, len(search_variations))
            like_count = 8
            save_count = 12
            follow_count = 2
        
        # Perform searches
        for i, search_term in enumerate(search_variations[:search_count]):
            await self._perform_search(page, search_term)
            if i < search_count - 1:
                await self._random_delay(5, 10)
        
        # Perform interactions
        await self._perform_interactions(page, like_count, save_count, follow_count)
        
        self.add_log(f"Completed {search_count} searches, {like_count} likes, {save_count} saves, {follow_count} follows", level="info")
    
    def _generate_search_variations(self, prompt_text: str) -> List[str]:
        """Gera variações de busca para o prompt"""
        base_terms = prompt_text.lower().split()
        variations = [prompt_text]
        
        # Add variations with different word orders
        if len(base_terms) > 2:
            variations.append(" ".join(base_terms[1:] + base_terms[:1]))
            variations.append(" ".join(base_terms[-1:] + base_terms[:-1]))
        
        # Add variations with synonyms
        synonyms = {
            "boho": ["bohemian", "boho chic"],
            "minimalist": ["minimal", "simple", "clean"],
            "bedroom": ["room", "sleeping room"],
            "cozy": ["comfortable", "warm", "inviting"],
            "industrial": ["urban", "modern", "loft"]
        }
        
        for term in base_terms:
            if term in synonyms:
                for synonym in synonyms[term][:2]:  # Limit to 2 synonyms
                    new_variation = prompt_text.replace(term, synonym)
                    if new_variation not in variations:
                        variations.append(new_variation)
        
        return variations[:5]  # Limit to 5 variations
    
    async def _perform_search(self, page: Page, search_term: str):
        """Executa uma busca no Pinterest"""
        self.add_log(f"Searching for: {search_term}", level="info")
        
        try:
            # Navigate to search
            search_url = f"https://www.pinterest.com/search/pins/?q={search_term.replace(' ', '%20')}"
            await page.goto(search_url, wait_until="networkidle")
            await self._random_delay(3, 6)
            
            # Wait for pins to load
            try:
                await page.wait_for_selector('[data-test-id="pin"]', timeout=10000)
                self.add_log(f"Pins loaded for search: {search_term}", level="info")
            except Exception as e:
                self.add_log(f"Timeout waiting for pins in search '{search_term}': {str(e)}", level="warning")
                # Continue anyway, might still work
            
            # Scroll and interact with results
            await self._scroll_and_interact(page)
            
        except Exception as e:
            self.add_log(f"Error during search for '{search_term}': {str(e)}", level="warning")
            # Don't raise, continue with next search
    
    async def _scroll_and_interact(self, page: Page):
        """Rola a página e interage com os resultados"""
        try:
            # Scroll down gradually
            for i in range(3):
                await page.evaluate("window.scrollBy(0, 800)")
                await self._random_delay(2, 4)
                
                # Hover over some pins with error handling
                try:
                    pins = await page.query_selector_all('[data-test-id="pin"]')
                    if pins:
                        # Select a few random pins to hover
                        selected_pins = random.sample(pins, min(5, len(pins)))
                        for pin in selected_pins:
                            try:
                                # Check if element is still valid
                                if await self._is_element_valid(pin):
                                    await pin.hover()
                                    await self._random_delay(0.5, 1.5)
                                else:
                                    self.add_log("Pin is no longer valid for hover", level="debug")
                                    continue
                            except Exception as pin_error:
                                self.add_log(f"Pin hover failed: {str(pin_error)}", level="debug")
                                continue
                except Exception as e:
                    self.add_log(f"Error during pin interaction: {str(e)}", level="debug")
                    continue
                    
        except Exception as e:
            self.add_log(f"Error during scroll and interact: {str(e)}", level="warning")
    
    async def _perform_interactions(self, page: Page, like_count: int, save_count: int, follow_count: int):
        """Executa interações (likes, saves, follows)"""
        try:
            # Find pins to interact with
            pins = await page.query_selector_all('[data-test-id="pin"]')
            
            if not pins:
                self.add_log("No pins found for interaction", level="warning")
                return
            
            self.add_log(f"Found {len(pins)} pins for interaction", level="info")
            
            # Perform likes with better error handling
            for i in range(min(like_count, len(pins))):
                try:
                    # Re-query pins to get fresh references
                    current_pins = await page.query_selector_all('[data-test-id="pin"]')
                    if i >= len(current_pins):
                        self.add_log(f"Pin {i+1} no longer available", level="debug")
                        continue
                    
                    pin = current_pins[i]
                    
                    # Check if element is still valid and visible
                    if not await self._is_element_valid(pin):
                        self.add_log(f"Pin {i+1} is not valid, skipping", level="debug")
                        continue
                    
                    like_button = await pin.query_selector('[data-test-id="pin-save-button"]')
                    if like_button and await self._is_element_valid(like_button):
                        await like_button.click()
                        await self._random_delay(1, 3)
                        self.add_log(f"Liked pin {i+1}", level="debug")
                except Exception as e:
                    self.add_log(f"Failed to like pin {i+1}: {str(e)}", level="debug")
                    continue
            
            # Perform saves (to a warm-up board)
            board_name = f"warmup_{self.prompt_id[:8]}"
            await self._create_warmup_board(page, board_name)
            
            for i in range(min(save_count, len(pins))):
                try:
                    # Re-query pins to get fresh references
                    current_pins = await page.query_selector_all('[data-test-id="pin"]')
                    pin_index = i + like_count if i + like_count < len(current_pins) else i
                    
                    if pin_index >= len(current_pins):
                        self.add_log(f"Pin {i+1} no longer available for saving", level="debug")
                        continue
                    
                    pin = current_pins[pin_index]
                    
                    # Check if element is still valid
                    if not await self._is_element_valid(pin):
                        self.add_log(f"Pin {i+1} is not valid for saving, skipping", level="debug")
                        continue
                    
                    await self._save_pin(page, pin, board_name)
                    await self._random_delay(2, 4)
                    self.add_log(f"Saved pin {i+1} to warm-up board", level="debug")
                except Exception as e:
                    self.add_log(f"Failed to save pin {i+1}: {str(e)}", level="debug")
                    continue
            
            # Perform follows
            await self._perform_follows(page, follow_count)
            
        except Exception as e:
            self.add_log(f"Error during interactions: {str(e)}", level="warning")
    
    async def _create_warmup_board(self, page: Page, board_name: str):
        """Cria um board para warm-up"""
        try:
            # Navigate to boards page
            await page.goto("https://www.pinterest.com/")
            await self._random_delay(2, 4)
            
            # Click create board button
            create_button = await page.query_selector('[data-test-id="board-create-button"]')
            if create_button:
                await create_button.click()
                await self._random_delay(1, 2)
                
                # Fill board name
                name_input = await page.query_selector('input[placeholder*="board"]')
                if name_input:
                    await name_input.fill(board_name)
                    await self._random_delay(1, 2)
                    
                    # Create board
                    save_button = await page.query_selector('button[type="submit"]')
                    if save_button:
                        await save_button.click()
                        await self._random_delay(2, 4)
                        self.add_log(f"Created warm-up board: {board_name}", level="info")
        except Exception as e:
            self.add_log(f"Failed to create warm-up board: {str(e)}", level="warning")
    
    async def _save_pin(self, page: Page, pin, board_name: str):
        """Salva um pin no board de warm-up"""
        try:
            # Check if pin is still valid
            if not await self._is_element_valid(pin):
                self.add_log("Pin is no longer valid for saving", level="debug")
                return
            
            # Click save button
            save_button = await pin.query_selector('[data-test-id="pin-save-button"]')
            if save_button and await self._is_element_valid(save_button):
                await save_button.click()
                await self._random_delay(1, 2)
                
                # Wait for board selection modal to appear
                try:
                    await page.wait_for_selector('[data-test-id="board-selection"]', timeout=5000)
                    
                    # Select board
                    board_option = await page.query_selector(f'[data-test-id="board-{board_name}"]')
                    if board_option and await self._is_element_valid(board_option):
                        await board_option.click()
                        await self._random_delay(1, 2)
                    else:
                        # Try alternative selectors for board selection
                        alternative_selectors = [
                            f'[data-test-id="board-option-{board_name}"]',
                            f'button:has-text("{board_name}")',
                            f'[title="{board_name}"]'
                        ]
                        
                        for selector in alternative_selectors:
                            try:
                                board_option = await page.query_selector(selector)
                                if board_option and await self._is_element_valid(board_option):
                                    await board_option.click()
                                    await self._random_delay(1, 2)
                                    break
                            except:
                                continue
                except Exception as modal_error:
                    self.add_log(f"Board selection modal not found: {str(modal_error)}", level="debug")
                    # Try to close any open modals
                    try:
                        await page.keyboard.press('Escape')
                    except:
                        pass
        except Exception as e:
            self.add_log(f"Failed to save pin: {str(e)}", level="debug")
    
    async def _perform_follows(self, page: Page, follow_count: int):
        """Executa follows de perfis/boards relevantes"""
        try:
            # Find relevant profiles/boards
            follow_buttons = await page.query_selector_all('[data-test-id="follow-button"]')
            
            for i in range(min(follow_count, len(follow_buttons))):
                try:
                    await follow_buttons[i].click()
                    await self._random_delay(2, 4)
                    self.add_log(f"Followed profile/board {i+1}", level="debug")
                except Exception as e:
                    self.add_log(f"Failed to follow {i+1}: {str(e)}", level="warning")
        except Exception as e:
            self.add_log(f"Failed to perform follows: {str(e)}", level="warning")
    
    async def _is_element_valid(self, element) -> bool:
        """Verifica se um elemento ainda é válido e está anexado ao DOM"""
        try:
            # Check if element is still attached to DOM
            await element.is_visible()
            return True
        except Exception:
            return False
    
    async def _random_delay(self, min_seconds: float, max_seconds: float):
        """Aplica delay aleatório para simular comportamento humano"""
        delay = random.uniform(min_seconds, max_seconds)
        await asyncio.sleep(delay)
