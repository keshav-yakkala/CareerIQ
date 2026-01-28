#!/usr/bin/env node
/**
 * Auto-Apply CLI - Command line interface for the auto-apply agent
 * Usage: node auto_apply_cli.js <jobUrl> <resumePath> [coverLetter] [email]
 */

const AutoApply = require('./auto_apply');
require('dotenv').config({ path: '../../.env' });

async function main() {
    console.log('╔════════════════════════════════════════════════════════════╗');
    console.log('║     AI Career Intelligence - Auto Apply CLI                ║');
    console.log('╚════════════════════════════════════════════════════════════╝\n');

    const args = process.argv.slice(2);

    if (args.length < 2) {
        console.log('Usage: node auto_apply_cli.js <jobUrl> <resumePath> [coverLetter] [email]');
        console.log('\nArguments:');
        console.log('  jobUrl      - URL of the job posting (required)');
        console.log('  resumePath  - Path to the resume file (required)');
        console.log('  coverLetter - Cover letter text (optional, default: generic)');
        console.log('  email       - Email address for application (optional)');
        console.log('\nExamples:');
        console.log('  node auto_apply_cli.js "https://linkedin.com/jobs/view/123" "./resume.pdf"');
        console.log('  node auto_apply_cli.js "https://naukri.com/job/123" "./resume.pdf" "I am excited..." "user@email.com"');
        process.exit(1);
    }

    const jobUrl = args[0];
    const resumePath = args[1];
    const coverLetter = args[2] || `I am excited to apply for this position and believe my skills and experience make me an excellent fit for this role. I am passionate about contributing to meaningful projects and growing with a dynamic team.`;
    const email = args[3] || process.env.USER_EMAIL || '';

    console.log('Configuration:');
    console.log(`  Job URL: ${jobUrl}`);
    console.log(`  Resume: ${resumePath}`);
    console.log(`  Email: ${email || '(not provided)'}`);
    console.log(`  Cover Letter: ${coverLetter.substring(0, 50)}...`);
    console.log('\n');

    const autoApply = new AutoApply();

    try {
        const result = await autoApply.apply(jobUrl, resumePath, coverLetter, email);

        console.log('\n═══════════════════════════════════════════════════════════');
        console.log('                    APPLICATION RESULT');
        console.log('═══════════════════════════════════════════════════════════');

        if (result.success) {
            console.log('✅ Status: SUCCESS');
            console.log('APPLY_SUCCESS');  // This marker is used by the backend to detect success
        } else {
            console.log('❌ Status: FAILED');
        }

        console.log(`Message: ${result.message}`);

        if (result.jobInfo) {
            console.log('\nJob Details:');
            console.log(`  Title: ${result.jobInfo.jobTitle}`);
            console.log(`  Company: ${result.jobInfo.company}`);
            console.log(`  Platform: ${result.jobInfo.platform}`);
        }

        console.log('═══════════════════════════════════════════════════════════\n');

        process.exit(result.success ? 0 : 1);

    } catch (error) {
        console.error(`\n❌ Fatal Error: ${error.message}`);
        console.error(error.stack);
        process.exit(1);
    }
}

main();
