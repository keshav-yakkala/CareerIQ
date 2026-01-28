/**
 * Email Notification Service for Job Applications
 * Sends email notifications when applications succeed or fail
 */

const nodemailer = require('nodemailer');
require('dotenv').config({ path: '../../.env' });

class EmailNotifier {
    constructor() {
        this.transporter = null;
        this.configured = false;
        this._initTransporter();
    }

    _initTransporter() {
        const host = process.env.EMAIL_HOST || 'smtp.gmail.com';
        const port = parseInt(process.env.EMAIL_PORT || '587');
        const user = process.env.EMAIL_USER;
        const pass = process.env.EMAIL_PASS;

        if (!user || !pass) {
            console.warn('[EmailNotifier] Email credentials not configured. Notifications disabled.');
            console.warn('[EmailNotifier] Set EMAIL_USER and EMAIL_PASS in .env file');
            return;
        }

        this.transporter = nodemailer.createTransport({
            host: host,
            port: port,
            secure: port === 465,
            auth: {
                user: user,
                pass: pass
            }
        });

        this.senderEmail = user;
        this.recipientEmail = process.env.NOTIFICATION_EMAIL || user;
        this.configured = true;
        console.log('[EmailNotifier] Email service configured successfully');
    }

    /**
     * Send application success notification
     * @param {Object} params - Notification parameters
     * @param {string} params.jobTitle - Title of the job
     * @param {string} params.company - Company name
     * @param {string} params.jobUrl - URL of the job posting
     * @param {string} params.platform - Job platform (LinkedIn, Naukri, etc.)
     * @param {string} params.timestamp - When the application was submitted
     */
    async sendSuccessNotification({ jobTitle, company, jobUrl, platform, timestamp }) {
        if (!this.configured) {
            console.log('[EmailNotifier] Skipping email - not configured');
            return { sent: false, reason: 'Email not configured' };
        }

        const subject = `✅ Application Submitted: ${jobTitle} at ${company}`;
        const html = `
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background: linear-gradient(135deg, #10b981, #059669); padding: 20px; border-radius: 10px 10px 0 0;">
                    <h1 style="color: white; margin: 0;">🎉 Application Submitted!</h1>
                </div>
                <div style="background: #f9fafb; padding: 20px; border-radius: 0 0 10px 10px;">
                    <h2 style="color: #1f2937; margin-top: 0;">${jobTitle}</h2>
                    <p style="color: #6b7280; font-size: 18px; margin: 5px 0;">at <strong>${company}</strong></p>
                    
                    <table style="width: 100%; margin: 20px 0;">
                        <tr>
                            <td style="padding: 10px; background: white; border-radius: 5px;">
                                <strong>Platform:</strong> ${platform || 'Unknown'}
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 10px; background: white; border-radius: 5px; margin-top: 5px;">
                                <strong>Applied:</strong> ${timestamp || new Date().toLocaleString()}
                            </td>
                        </tr>
                    </table>
                    
                    <a href="${jobUrl}" style="display: inline-block; background: #3b82f6; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; margin-top: 10px;">
                        View Job Posting →
                    </a>
                    
                    <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;">
                    <p style="color: #9ca3af; font-size: 12px;">
                        Sent by AI Career Intelligence System 🤖
                    </p>
                </div>
            </div>
        `;

        return this._sendEmail(subject, html);
    }

    /**
     * Send application failure notification
     * @param {Object} params - Notification parameters
     */
    async sendFailureNotification({ jobTitle, company, jobUrl, platform, error, timestamp }) {
        if (!this.configured) {
            console.log('[EmailNotifier] Skipping email - not configured');
            return { sent: false, reason: 'Email not configured' };
        }

        const subject = `⚠️ Application Failed: ${jobTitle} at ${company}`;
        const html = `
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background: linear-gradient(135deg, #ef4444, #dc2626); padding: 20px; border-radius: 10px 10px 0 0;">
                    <h1 style="color: white; margin: 0;">⚠️ Application Failed</h1>
                </div>
                <div style="background: #f9fafb; padding: 20px; border-radius: 0 0 10px 10px;">
                    <h2 style="color: #1f2937; margin-top: 0;">${jobTitle}</h2>
                    <p style="color: #6b7280; font-size: 18px; margin: 5px 0;">at <strong>${company}</strong></p>
                    
                    <div style="background: #fef2f2; border: 1px solid #fecaca; padding: 15px; border-radius: 5px; margin: 20px 0;">
                        <p style="color: #991b1b; margin: 0;"><strong>Error:</strong> ${error || 'Unknown error'}</p>
                    </div>
                    
                    <table style="width: 100%; margin: 20px 0;">
                        <tr>
                            <td style="padding: 10px; background: white; border-radius: 5px;">
                                <strong>Platform:</strong> ${platform || 'Unknown'}
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 10px; background: white; border-radius: 5px;">
                                <strong>Attempted:</strong> ${timestamp || new Date().toLocaleString()}
                            </td>
                        </tr>
                    </table>
                    
                    <p style="color: #4b5563;">You may need to apply manually:</p>
                    <a href="${jobUrl}" style="display: inline-block; background: #3b82f6; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px;">
                        Apply Manually →
                    </a>
                    
                    <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;">
                    <p style="color: #9ca3af; font-size: 12px;">
                        Sent by AI Career Intelligence System 🤖
                    </p>
                </div>
            </div>
        `;

        return this._sendEmail(subject, html);
    }

    async _sendEmail(subject, html) {
        try {
            const info = await this.transporter.sendMail({
                from: `"AI Career System" <${this.senderEmail}>`,
                to: this.recipientEmail,
                subject: subject,
                html: html
            });

            console.log(`[EmailNotifier] Email sent: ${info.messageId}`);
            return { sent: true, messageId: info.messageId };
        } catch (error) {
            console.error(`[EmailNotifier] Failed to send email: ${error.message}`);
            return { sent: false, error: error.message };
        }
    }
}

module.exports = EmailNotifier;
