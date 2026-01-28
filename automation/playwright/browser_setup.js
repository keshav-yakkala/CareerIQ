const { firefox } = require('playwright-extra');
const stealth = require('puppeteer-extra-plugin-stealth')();

// Use stealth plugin
firefox.use(stealth);

class BrowserSetup {
    /**
     * Initialize browser with configurable options
     * @param {Object} options - Configuration options
     * @param {boolean} options.headless - Run in headless mode (default: false for user visibility)
     * @param {number} options.slowMo - Delay between actions in ms (default: 100 for human-like)
     */
    async init(options = {}) {
        const headless = options.headless !== undefined ? options.headless : false;
        const slowMo = options.slowMo || 100;

        console.log(`[BrowserSetup] Launching Firefox in ${headless ? 'headless' : 'VISIBLE'} mode`);
        console.log(`[BrowserSetup] SlowMo: ${slowMo}ms between actions`);

        this.browser = await firefox.launch({
            headless: headless,
            slowMo: slowMo,
            args: [
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-accelerated-2d-canvas',
                '--disable-gpu',
                '--hide-scrollbars'
            ]
        });

        this.context = await this.browser.newContext({
            userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
            viewport: { width: 1920, height: 1080 },
            locale: 'en-US',
            timezoneId: 'Asia/Kolkata',
            extraHTTPHeaders: {
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
                'Accept-Encoding': 'gzip, deflate, br',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Sec-Fetch-User': '?1',
                'DNT': '1'
            }
        });

        // Set default timeout
        this.context.setDefaultTimeout(30000);
        this.context.setDefaultNavigationTimeout(60000);

        this.page = await this.context.newPage();

        // Anti-bot detection: Override navigator.webdriver and automation flags
        await this.page.addInitScript(() => {
            // Remove webdriver property
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });

            // Override plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });

            // Override languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });

            // Remove automation flags from Chrome
            if (window.chrome) {
                window.chrome.runtime = {};
            }

            // Override permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        });

        // Log console messages from the page
        this.page.on('console', msg => {
            if (msg.type() === 'error') {
                console.log(`[Page Error]: ${msg.text()}`);
            }
        });

        return this.page;
    }

    async cleanup() {
        if (this.browser) {
            console.log('[BrowserSetup] Closing browser...');
            await this.browser.close();
        }
    }

    async screenshot(page, filename) {
        const path = `screenshots/${filename}`;
        await page.screenshot({ path, fullPage: true });
        console.log(`[BrowserSetup] Screenshot saved: ${path}`);
        return path;
    }
}

module.exports = BrowserSetup;
