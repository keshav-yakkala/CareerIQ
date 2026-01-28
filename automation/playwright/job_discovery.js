const BrowserSetup = require('./browser_setup');

class JobDiscovery {
    constructor() {
        this.browserSetup = new BrowserSetup();
    }

    async scrapeNaukri(query, location) {
        const page = await this.browserSetup.init();
        const locPath = location.toLowerCase().replace(/ /g, '-');
        const url = `https://www.naukri.com/jobs-in-${locPath}?k=${encodeURIComponent(query.toLowerCase())}`;

        console.log(`Searching Naukri: ${url}`);
        await page.goto(url, { waitUntil: 'load' });

        try {
            await page.waitForSelector('.srp-jobtuple-wrapper', { timeout: 10000 });
        } catch (e) {
            console.log('Naukri job containers not found within timeout.');
            await page.screenshot({ path: 'naukri_cli_error.png' });
        }

        const jobs = await page.$$eval('.srp-jobtuple-wrapper', cards => {
            return cards.map(card => ({
                title: card.querySelector('a.title')?.innerText.trim(),
                company: card.querySelector('a.comp-name, .comp-name')?.innerText.trim(),
                url: card.querySelector('a.title')?.href,
                platform: 'Naukri'
            }));
        });

        await this.browserSetup.cleanup();
        return jobs;
    }

    async scrapeIndeed(query, location) {
        const page = await this.browserSetup.init();
        const url = `https://www.indeed.com/jobs?q=${encodeURIComponent(query)}&l=${encodeURIComponent(location)}`;

        console.log(`Searching Indeed: ${url}`);
        // Indeed often blocks headless browsers; نحاول (we try)
        await page.goto(url, { waitUntil: 'networkidle' });
        await page.waitForTimeout(3000);

        const jobs = await page.$$eval('.job_seen_beacon', cards => {
            return cards.map(card => ({
                title: card.querySelector('h2.jobTitle')?.innerText.trim(),
                company: card.querySelector('[data-testid="company-name"]')?.innerText.trim(),
                url: card.querySelector('a.jcs-JobTitle')?.href,
                platform: 'Indeed'
            }));
        });

        await this.browserSetup.cleanup();
        return jobs;
    }

    async scrapeInternshala(query) {
        const page = await this.browserSetup.init();
        const url = `https://internshala.com/internships/keywords-${encodeURIComponent(query)}`;

        console.log(`Searching Internshala: ${url}`);
        await page.goto(url);
        await page.waitForTimeout(3000);

        const jobs = await page.$$eval('.internship_meta', cards => {
            return cards.map(card => ({
                title: card.querySelector('.profile')?.innerText.trim(),
                company: card.querySelector('.company_name')?.innerText.trim(),
                url: 'https://internshala.com' + card.querySelector('.profile a')?.getAttribute('href'),
                platform: 'Internshala'
            }));
        });

        await this.browserSetup.cleanup();
        return jobs;
    }

    async scrapeLinkedIn(query, location) {
        const page = await this.browserSetup.init();
        const url = `https://www.linkedin.com/jobs/search?keywords=${encodeURIComponent(query)}&location=${encodeURIComponent(location)}`;

        console.log(`Searching LinkedIn: ${url}`);
        await page.goto(url);

        // Handle infinite scroll
        await page.evaluate(async () => {
            for (let i = 0; i < 2; i++) {
                window.scrollBy(0, window.innerHeight);
                await new Promise(r => setTimeout(r, 1000));
            }
        });

        const jobs = await page.$$eval('.base-card', cards => {
            return cards.map(card => ({
                title: card.querySelector('.base-search-card__title')?.innerText.trim(),
                company: card.querySelector('.base-search-card__subtitle')?.innerText.trim(),
                url: card.querySelector('.base-card__full-link')?.href,
                platform: 'LinkedIn'
            }));
        });

        await this.browserSetup.cleanup();
        return jobs;
    }

    async scrapeFoundit(query, location) {
        const page = await this.browserSetup.init();
        const url = `https://www.foundit.in/srp/results?query=${encodeURIComponent(query.toLowerCase())}&locations=${encodeURIComponent(location.toLowerCase())}`;

        console.log(`Searching Foundit: ${url}`);
        await page.goto(url, { waitUntil: 'load' });

        try {
            await page.waitForSelector('.cardContainer', { timeout: 10000 });
        } catch (e) {
            console.log('Foundit job containers not found within timeout.');
            await page.screenshot({ path: 'foundit_cli_error.png' });
        }

        const jobs = await page.$$eval('.cardContainer', cards => {
            return cards.map(card => {
                const titleEl = card.querySelector('.jobTitle, div[class*="title"]');
                const companyEl = card.querySelector('.companyName, p[class*="company"], .info-org') || card.querySelector('p');
                const linkEl = card.querySelector('a'); // Usually the first link or the title link

                return {
                    title: titleEl?.innerText.trim(),
                    company: companyEl?.innerText.trim(),
                    url: linkEl?.href,
                    platform: 'Foundit'
                };
            });
        });

        await this.browserSetup.cleanup();
        return jobs;
    }
}

module.exports = JobDiscovery;
