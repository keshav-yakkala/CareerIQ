const JobDiscovery = require('./job_discovery');

async function run() {
    const query = process.argv[2] || 'Software Engineer';
    const location = process.argv[3] || 'Remote';
    const platformsStr = process.argv[4] || 'LinkedIn';
    const platforms = platformsStr.split(',').map(s => s.trim());

    console.log(`Starting discovery for: ${query} in ${location} on platforms: ${platforms.join(', ')}`);

    const discovery = new JobDiscovery();
    let allJobs = [];

    try {
        for (const platform of platforms) {
            try {
                let jobs = [];
                if (platform.toLowerCase() === 'linkedin') {
                    jobs = await discovery.scrapeLinkedIn(query, location);
                } else if (platform.toLowerCase() === 'naukri') {
                    jobs = await discovery.scrapeNaukri(query, location);
                } else if (platform.toLowerCase() === 'indeed') {
                    jobs = await discovery.scrapeIndeed(query, location);
                } else if (platform.toLowerCase() === 'internshala') {
                    jobs = await discovery.scrapeInternshala(query);
                } else if (platform.toLowerCase() === 'foundit') {
                    jobs = await discovery.scrapeFoundit(query, location);
                }

                allJobs = allJobs.concat(jobs);
                console.log(`Found ${jobs.length} jobs on ${platform}`);
            } catch (err) {
                console.error(`Failed to scrape ${platform}: ${err.message}`);
            }
        }

        console.log('RESULTS_START');
        console.log(JSON.stringify(allJobs));
        console.log('RESULTS_END');
    } catch (err) {
        console.error(`Discovery process failed: ${err.message}`);
        process.exit(1);
    }
}

run();
