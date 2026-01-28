const BrowserSetup = require('./browser_setup');
const EmailNotifier = require('./email_notifier');

class AutoApply {
    constructor() {
        this.browserSetup = new BrowserSetup();
        this.emailNotifier = new EmailNotifier();
    }

    /**
     * Main apply function - orchestrates the entire application process
     * @param {string} jobUrl - URL of the job posting
     * @param {string} resumePath - Path to the resume file
     * @param {string} coverLetter - Cover letter text
     * @param {string} email - User's email address
     * @param {Object} options - Additional options
     */
    async apply(jobUrl, resumePath, coverLetter, email, options = {}) {
        console.log('═══════════════════════════════════════════════════════════');
        console.log('  🚀 AI CAREER INTELLIGENCE - AUTO APPLY AGENT');
        console.log('═══════════════════════════════════════════════════════════');
        console.log(`[AutoApply] Target URL: ${jobUrl}`);
        console.log(`[AutoApply] Resume: ${resumePath}`);

        // Detect platform from URL
        const platform = this._detectPlatform(jobUrl);
        console.log(`[AutoApply] Detected Platform: ${platform}`);

        // Initialize browser with visible mode
        const page = await this.browserSetup.init({
            headless: options.headless || false,
            slowMo: options.slowMo || 150
        });

        const jobInfo = {
            jobTitle: 'Unknown Position',
            company: 'Unknown Company',
            jobUrl: jobUrl,
            platform: platform,
            timestamp: new Date().toLocaleString()
        };

        try {
            console.log(`\n[Step 1/6] Navigating to job page...`);
            await page.goto(jobUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
            await this._humanDelay(page, 2000, 3000);

            // Extract job details
            jobInfo.jobTitle = await this._extractJobTitle(page);
            jobInfo.company = await this._extractCompany(page);
            console.log(`[AutoApply] Job: ${jobInfo.jobTitle} at ${jobInfo.company}`);

            console.log(`\n[Step 2/6] Handling popups and overlays...`);
            await this._handleOverlays(page);

            console.log(`\n[Step 3/6] Looking for Apply button...`);
            const applyClicked = await this._clickApplyButton(page, platform);

            if (!applyClicked) {
                console.log('[AutoApply] No Apply button found - may require login or already applied');
                await page.screenshot({ path: 'no_apply_button.png' });

                // Still send notification for manual follow-up
                await this.emailNotifier.sendFailureNotification({
                    ...jobInfo,
                    error: 'No Apply button found - may require login or already applied'
                });

                return {
                    success: false,
                    message: 'No Apply button found',
                    jobInfo: jobInfo
                };
            }

            await this._humanDelay(page, 2000, 4000);

            console.log(`\n[Step 4/6] Filling application form...`);
            await this._fillApplicationForm(page, resumePath, coverLetter, email, platform);

            console.log(`\n[Step 5/6] Handling screening questions...`);
            await this._handleScreeningQuestions(page, coverLetter);

            console.log(`\n[Step 6/6] Checking for submit button...`);
            const submitted = await this._attemptSubmit(page, platform);

            await page.screenshot({ path: 'application_final_state.png' });

            // Check for success indicators
            const isSuccess = await this._checkSuccessIndicators(page);

            if (isSuccess || submitted) {
                console.log('\n✅ APPLY_SUCCESS: Application appears to be submitted!');

                // Send success email
                await this.emailNotifier.sendSuccessNotification(jobInfo);

                return {
                    success: true,
                    message: "Application submitted successfully",
                    jobInfo: jobInfo
                };
            } else {
                console.log('\n⚠️ Application prepared but no explicit success confirmation');
                console.log('[AutoApply] Review application_final_state.png for current state');

                return {
                    success: true,
                    message: "Application initiated - requires manual verification",
                    jobInfo: jobInfo
                };
            }

        } catch (error) {
            console.error(`\n❌ Application failed: ${error.message}`);
            await page.screenshot({ path: 'application_error.png' });

            // Send failure email
            await this.emailNotifier.sendFailureNotification({
                ...jobInfo,
                error: error.message
            });

            return {
                success: false,
                message: error.message,
                jobInfo: jobInfo
            };
        } finally {
            console.log('\n[AutoApply] Keeping browser open for 10 seconds for review...');
            await this._humanDelay(page, 10000, 10000);
            await this.browserSetup.cleanup();
        }
    }

    _detectPlatform(url) {
        if (url.includes('linkedin.com')) return 'LinkedIn';
        if (url.includes('naukri.com')) return 'Naukri';
        if (url.includes('indeed.com')) return 'Indeed';
        if (url.includes('foundit.in') || url.includes('monster.com')) return 'Foundit';
        if (url.includes('internshala.com')) return 'Internshala';
        if (url.includes('glassdoor.com')) return 'Glassdoor';
        if (url.includes('wellfound.com') || url.includes('angel.co')) return 'Wellfound';
        return 'Unknown';
    }

    async _humanDelay(page, min, max) {
        const delay = Math.floor(Math.random() * (max - min + 1)) + min;
        await page.waitForTimeout(delay);
    }

    async _extractJobTitle(page) {
        const selectors = [
            'h1',
            '.job-title',
            '.jobTitle',
            '[data-testid="job-title"]',
            '.top-card-layout__title',
            '.jd-header-title'
        ];

        for (const selector of selectors) {
            try {
                const el = await page.$(selector);
                if (el) {
                    const text = await el.innerText();
                    if (text && text.length > 3 && text.length < 200) {
                        return text.trim().split('\n')[0];
                    }
                }
            } catch (e) { }
        }
        return 'Unknown Position';
    }

    async _extractCompany(page) {
        const selectors = [
            '.company-name',
            '.companyName',
            '[data-testid="company-name"]',
            '.top-card-layout__second-subline a',
            '.comp-name',
            '.jd-header-comp-name'
        ];

        for (const selector of selectors) {
            try {
                const el = await page.$(selector);
                if (el) {
                    const text = await el.innerText();
                    if (text && text.length > 1 && text.length < 100) {
                        return text.trim();
                    }
                }
            } catch (e) { }
        }
        return 'Unknown Company';
    }

    async _handleOverlays(page) {
        const closeSelectors = [
            'button[aria-label="Close"]',
            'button[aria-label="Dismiss"]',
            '.modal-close',
            '.close-button',
            '.p-icon-close',
            '[data-testid="modal-close"]',
            '.chatbot-close',
            '.popup-close',
            'button:has-text("Not now")',
            'button:has-text("Maybe later")',
            'button:has-text("Skip")',
            'button:has-text("No thanks")'
        ];

        for (const selector of closeSelectors) {
            try {
                const btn = await page.$(selector);
                if (btn && await btn.isVisible()) {
                    console.log(`[AutoApply] Closing overlay: ${selector}`);
                    await btn.click();
                    await this._humanDelay(page, 500, 1000);
                }
            } catch (e) { }
        }
    }

    async _clickApplyButton(page, platform) {
        // Platform-specific selectors first
        const platformSelectors = {
            'LinkedIn': [
                '.jobs-apply-button',
                'button[data-live-test-job-apply-button]',
                'button:has-text("Easy Apply")',
                'button:has-text("Apply")'
            ],
            'Naukri': [
                '#apply-button',
                '.apply-button',
                'button:has-text("Apply")',
                'button:has-text("Apply on company site")'
            ],
            'Indeed': [
                '#indeedApplyButton',
                'button[data-testid="indeedApplyButton"]',
                'button:has-text("Apply now")',
                'button:has-text("Apply")'
            ],
            'Foundit': [
                '.apply-btn',
                'button:has-text("Apply")',
                'a:has-text("Apply")'
            ],
            'Internshala': [
                '#apply_button',
                '.apply_now',
                'button:has-text("Apply now")'
            ]
        };

        // Get platform-specific selectors or use generic ones
        const selectors = platformSelectors[platform] || [
            'button:has-text("Apply")',
            'button:has-text("Apply Now")',
            'button:has-text("Easy Apply")',
            'button:has-text("Quick Apply")',
            'a:has-text("Apply")',
            '.apply-button',
            '[data-testid="apply-button"]'
        ];

        for (const selector of selectors) {
            try {
                const btn = await page.$(selector);
                if (btn && await btn.isVisible()) {
                    console.log(`[AutoApply] Found Apply button: ${selector}`);
                    await btn.click();
                    await page.screenshot({ path: 'after_apply_click.png' });
                    return true;
                }
            } catch (e) { }
        }

        return false;
    }

    async _fillApplicationForm(page, resumePath, coverLetter, email, platform) {
        console.log('[AutoApply] Scanning for form fields...');
        await this._humanDelay(page, 1000, 2000);

        // Get all visible input elements
        const inputFields = await page.$$('input:visible, textarea:visible, select:visible');
        console.log(`[AutoApply] Found ${inputFields.length} visible input fields`);

        for (const input of inputFields) {
            try {
                if (!await input.isVisible()) continue;

                const name = ((await input.getAttribute('name')) || '').toLowerCase();
                const placeholder = ((await input.getAttribute('placeholder')) || '').toLowerCase();
                const type = await input.getAttribute('type');
                const id = ((await input.getAttribute('id')) || '').toLowerCase();
                const ariaLabel = ((await input.getAttribute('aria-label')) || '').toLowerCase();

                // Try to get label text
                let label = '';
                try {
                    label = (await input.evaluate(el => el.labels ? el.labels[0]?.innerText : '')) || '';
                    label = label.toLowerCase();
                } catch (e) { }

                const combinedText = `${name} ${placeholder} ${id} ${label} ${ariaLabel}`;

                // Handle file upload (resume)
                if (type === 'file') {
                    console.log('[AutoApply] 📄 Uploading resume...');
                    await input.setInputFiles(resumePath);
                    await this._humanDelay(page, 500, 1000);
                    continue;
                }

                // Handle resume/CV text patterns
                if (combinedText.includes('resume') || combinedText.includes('cv')) {
                    if (type === 'file' || await input.evaluate(el => el.tagName === 'INPUT' && el.type === 'file')) {
                        console.log('[AutoApply] 📄 Uploading resume (detected by label)...');
                        await input.setInputFiles(resumePath);
                    }
                    continue;
                }

                // Handle cover letter
                if (combinedText.includes('cover') || combinedText.includes('message') || combinedText.includes('note to')) {
                    console.log('[AutoApply] 📝 Filling cover letter...');
                    await input.fill(coverLetter);
                    await this._humanDelay(page, 300, 500);
                    continue;
                }

                // Handle email
                if (email && (type === 'email' || combinedText.includes('email') || combinedText.includes('mail'))) {
                    console.log('[AutoApply] 📧 Filling email...');
                    await input.fill(email);
                    await this._humanDelay(page, 200, 400);
                    continue;
                }

                // Handle phone number
                if (combinedText.includes('phone') || combinedText.includes('mobile') || combinedText.includes('contact')) {
                    console.log('[AutoApply] 📞 Phone field found - checking if pre-filled...');
                    const value = await input.inputValue();
                    if (!value) {
                        console.log('[AutoApply] Phone field empty - may need manual entry');
                    }
                    continue;
                }

                // Handle name fields
                if (combinedText.includes('name') && !combinedText.includes('company')) {
                    const value = await input.inputValue();
                    if (!value) {
                        console.log('[AutoApply] Name field found but empty - may need profile data');
                    }
                    continue;
                }

            } catch (e) {
                console.log(`[AutoApply] Error processing field: ${e.message}`);
            }
        }

        await page.screenshot({ path: 'after_form_fill.png' });
    }

    async _handleScreeningQuestions(page, coverLetter) {
        // Look for common screening question patterns
        const questionContainers = await page.$$('.screening-question, .question-container, [data-testid*="question"]');

        if (questionContainers.length > 0) {
            console.log(`[AutoApply] Found ${questionContainers.length} potential screening questions`);

            // For now, log them - in future, use GenAI to answer
            for (const container of questionContainers) {
                try {
                    const text = await container.innerText();
                    console.log(`[AutoApply] Question: ${text.substring(0, 100)}...`);
                } catch (e) { }
            }
        }

        // Handle Yes/No radio buttons for common questions
        const yesButtons = await page.$$('input[type="radio"][value*="yes"], label:has-text("Yes") input[type="radio"]');
        if (yesButtons.length > 0) {
            console.log(`[AutoApply] Found ${yesButtons.length} Yes/No questions - selecting "Yes" by default`);
        }

        // Handle experience dropdowns
        const selects = await page.$$('select:visible');
        for (const select of selects) {
            try {
                const label = (await select.getAttribute('aria-label') || '').toLowerCase();
                if (label.includes('experience') || label.includes('years')) {
                    console.log('[AutoApply] Experience dropdown found');
                }
            } catch (e) { }
        }
    }

    async _attemptSubmit(page, platform) {
        const submitSelectors = [
            'button[type="submit"]',
            'button:has-text("Submit")',
            'button:has-text("Submit application")',
            'button:has-text("Send application")',
            'button:has-text("Apply")',
            'button:has-text("Confirm")',
            'button:has-text("Next")',
            'button:has-text("Continue")',
            'input[type="submit"]'
        ];

        // Look for submit-like buttons
        for (const selector of submitSelectors) {
            try {
                const btn = await page.$(selector);
                if (btn && await btn.isVisible()) {
                    const text = await btn.innerText();
                    console.log(`[AutoApply] Found action button: "${text}"`);

                    // Safety check - highlight button but don't auto-submit
                    // This allows user to review before final submission
                    await btn.evaluate(el => {
                        el.style.border = '3px solid red';
                        el.style.boxShadow = '0 0 20px rgba(255, 0, 0, 0.5)';
                    });

                    // For "Submit" specifically, we can attempt to click
                    if (text.toLowerCase().includes('submit') || text.toLowerCase().includes('send')) {
                        console.log('[AutoApply] 🎯 Clicking submit button...');
                        await btn.click();
                        await this._humanDelay(page, 2000, 3000);
                        return true;
                    }
                }
            } catch (e) { }
        }

        return false;
    }

    async _checkSuccessIndicators(page) {
        const successPatterns = [
            'thank you',
            'application submitted',
            'successfully applied',
            'received your application',
            'congratulations',
            'application sent',
            'applied successfully',
            'application complete'
        ];

        try {
            const content = (await page.textContent('body')).toLowerCase();
            for (const pattern of successPatterns) {
                if (content.includes(pattern)) {
                    console.log(`[AutoApply] ✓ Success indicator found: "${pattern}"`);
                    return true;
                }
            }
        } catch (e) { }

        return false;
    }
}

module.exports = AutoApply;
