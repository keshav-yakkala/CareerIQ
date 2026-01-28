'use client';

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const initialData = [
    { name: 'Mon', jobs: 45, apps: 4, match: 82 },
    { name: 'Tue', jobs: 52, apps: 7, match: 85 },
    { name: 'Wed', jobs: 48, apps: 5, match: 88 },
    { name: 'Thu', jobs: 61, apps: 12, match: 91 },
    { name: 'Fri', jobs: 55, apps: 9, match: 94 },
];

export default function Dashboard() {
    const [isDiscovering, setIsDiscovering] = useState(false);
    const [isUploading, setIsUploading] = useState(false);
    const [logs, setLogs] = useState([
        { agent: "System", text: "Welcome! Upload your resume to get started." },
    ]);
    const [serverStatus, setServerStatus] = useState('unknown');
    const [discoveredJobs, setDiscoveredJobs] = useState([]);
    const [resumeData, setResumeData] = useState(null);
    const [matchingJobId, setMatchingJobId] = useState(null);
    const [matchResults, setMatchResults] = useState({});
    const [selectedPlatforms, setSelectedPlatforms] = useState(['LinkedIn', 'Naukri']);
    const [applyingJobId, setApplyingJobId] = useState(null);
    const [resumeFilename, setResumeFilename] = useState(null);
    const [appsSent, setAppsSent] = useState(0);
    const [avgMatch, setAvgMatch] = useState(0);
    const [userEmail, setUserEmail] = useState('');
    const [showEmailPrompt, setShowEmailPrompt] = useState(false);
    const [pendingJobApply, setPendingJobApply] = useState(null);

    // Real-time application modal state
    const [showApplicationModal, setShowApplicationModal] = useState(false);
    const [applicationProgress, setApplicationProgress] = useState([]);
    const [currentApplicationJob, setCurrentApplicationJob] = useState(null);
    const [applicationStatus, setApplicationStatus] = useState('idle'); // idle, running, success, failed

    const platforms = ['LinkedIn', 'Naukri', 'Indeed', 'Internshala', 'Foundit'];
    const fileInputRef = useRef(null);
    const jobsSectionRef = useRef(null);

    // Calculate dynamic stats
    useEffect(() => {
        if (Object.keys(matchResults).length > 0) {
            const scores = Object.values(matchResults).map(r => r.match_score || r.ats_score || 0);
            const avg = scores.reduce((a, b) => a + b, 0) / scores.length;
            setAvgMatch(Math.round(avg));
        }
    }, [matchResults]);

    // Health check
    useEffect(() => {
        const checkHealth = async () => {
            try {
                const response = await fetch('http://127.0.0.1:8000/api/v1/system/health');
                if (response.ok) {
                    setServerStatus('online');
                } else {
                    setServerStatus('offline');
                }
            } catch (err) {
                setServerStatus('offline');
            }
        };

        checkHealth();
        const interval = setInterval(checkHealth, 10000);
        return () => clearInterval(interval);
    }, []);

    const addLog = useCallback((agent, text) => {
        setLogs(prev => [{ agent, text, time: new Date().toLocaleTimeString() }, ...prev.slice(0, 49)]);
    }, []);

    const addProgress = useCallback((step, status = 'running') => {
        setApplicationProgress(prev => [...prev, { step, status, time: new Date().toLocaleTimeString() }]);
    }, []);

    const handleUploadClick = () => {
        fileInputRef.current.click();
    };

    const handleFileChange = async (event) => {
        const file = event.target.files[0];
        if (!file) return;

        setIsUploading(true);
        addLog("System", `Uploading resume: ${file.name}...`);

        const formData = new FormData();
        formData.append("file", file);

        try {
            const response = await fetch('http://127.0.0.1:8000/api/v1/resumes/upload', {
                method: 'POST',
                body: formData,
            });
            const result = await response.json();

            if (response.ok) {
                if (result.data.error) {
                    addLog("Error", `Parsing error: ${result.data.error}`);
                } else {
                    setResumeData(result.data);
                    setResumeFilename(result.filename);
                    addLog("Resume Agent", `✓ Parsed ${file.name}. Found ${result.data.skills?.length || 0} skills.`);
                }
            } else {
                addLog("Error", `Upload failed: ${result.detail || 'Unknown error'}`);
            }
        } catch (err) {
            addLog("Error", "Backend server not responding. Start with: uvicorn app.main:app --reload");
            setServerStatus('offline');
        } finally {
            setIsUploading(false);
        }
    };

    const handleStartDiscovery = async () => {
        setIsDiscovering(true);
        addLog("Discovery Agent", "Scanning job platforms...");

        try {
            const response = await fetch('http://127.0.0.1:8000/api/v1/jobs/discover', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    query: resumeData ? "" : 'Software Engineer',
                    location: 'Remote',
                    platforms: selectedPlatforms,
                    resume_data: resumeData
                })
            });
            const result = await response.json();

            if (result.status === 'success') {
                setDiscoveredJobs(result.jobs || []);
                addLog("Discovery Agent", `Found ${result.count || 0} jobs on ${selectedPlatforms.join(', ')}`);
                setTimeout(() => {
                    jobsSectionRef.current?.scrollIntoView({ behavior: 'smooth' });
                }, 500);
            } else {
                addLog("Error", `Discovery failed: ${result.message}`);
            }
        } catch (err) {
            addLog("Error", "Backend server not responding");
            setServerStatus('offline');
        } finally {
            setIsDiscovering(false);
        }
    };

    const handleMatchJob = async (job, index) => {
        if (!resumeData) {
            addLog("System", "Please upload a resume first to run AI matching.");
            return;
        }

        setMatchingJobId(index);
        addLog("Match Agent", `Analyzing fit for '${job.title}'...`);

        try {
            const response = await fetch('http://127.0.0.1:8000/api/v1/jobs/match', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    job_data: {
                        title: job.title,
                        company: job.company,
                        description: `Job at ${job.company} for ${job.title}. Link: ${job.url}`
                    },
                    resume_text: JSON.stringify(resumeData),
                    resume_skills: resumeData.skills || []
                })
            });
            const result = await response.json();
            setMatchResults(prev => ({ ...prev, [index]: result }));
            addLog("Match Agent", `${job.title}: ${result.match_score || result.ats_score}% match`);
        } catch (err) {
            addLog("Error", "Failed to analyze job match");
        } finally {
            setMatchingJobId(null);
        }
    };

    const handleAutoApply = (job, index) => {
        if (!userEmail) {
            setPendingJobApply({ job, index });
            setShowEmailPrompt(true);
            return;
        }
        executeAutoApply(job, index);
    };

    const executeAutoApply = async (job, index) => {
        // Show the real-time application modal
        setCurrentApplicationJob(job);
        setApplicationProgress([]);
        setApplicationStatus('running');
        setShowApplicationModal(true);
        setApplyingJobId(index);

        addProgress('Initializing browser automation...');
        addLog("Auto-Apply Agent", `Starting application for '${job.title}'`);

        try {
            addProgress('Connecting to job portal...');

            const response = await fetch('http://127.0.0.1:8000/api/v1/jobs/apply', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    url: job.url,
                    resume_path: resumeFilename,
                    email: userEmail,
                    explanation: matchResults[index]?.explanations?.join(" ") || "I am excited to apply for this role.",
                    job_title: job.title,
                    company: job.company
                })
            });
            const result = await response.json();

            if (result.status === 'success') {
                addProgress('Resume uploaded successfully', 'success');
                addProgress('Form fields completed', 'success');
                addProgress('Application submitted!', 'success');
                setApplicationStatus('success');
                setAppsSent(prev => prev + 1);
                addLog("Auto-Apply Agent", `✓ Applied to ${job.title} at ${job.company}`);
                addLog("Email Agent", `Notification sent to ${userEmail}`);
            } else if (result.status === 'partial') {
                addProgress('Application initiated', 'warning');
                addProgress('May require manual completion', 'warning');
                setApplicationStatus('partial');
                addLog("Auto-Apply Agent", `Application started - may need manual completion`);
            } else {
                addProgress(`Error: ${result.message}`, 'error');
                setApplicationStatus('failed');
                addLog("Error", `Application failed: ${result.message}`);
            }
        } catch (err) {
            addProgress('Connection failed', 'error');
            setApplicationStatus('failed');
            addLog("Error", "Failed to connect for auto-apply");
        } finally {
            setApplyingJobId(null);
            setPendingJobApply(null);
        }
    };

    const togglePlatform = (platform) => {
        setSelectedPlatforms(prev =>
            prev.includes(platform)
                ? prev.filter(p => p !== platform)
                : [...prev, platform]
        );
    };

    return (
        <div className="p-8 min-h-screen bg-gradient-to-br from-gray-900 via-black to-gray-900">
            <input
                type="file"
                ref={fileInputRef}
                onChange={handleFileChange}
                className="hidden"
                accept=".pdf,.docx"
            />

            {/* Header */}
            <header className="flex flex-col lg:flex-row justify-between items-start lg:items-center mb-12 gap-6">
                <div>
                    <h1 className="text-4xl font-bold bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-600 bg-clip-text text-transparent">
                        AI Career Intelligence
                    </h1>
                    <p className="text-gray-500 text-sm mt-1">Autonomous Job Application System</p>
                </div>
                <div className="flex flex-wrap items-center gap-4">
                    <div className="flex items-center gap-2 text-sm">
                        <div className={`w-3 h-3 rounded-full ${serverStatus === 'online' ? 'bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.6)]' : serverStatus === 'offline' ? 'bg-red-500' : 'bg-gray-500 animate-pulse'}`}></div>
                        <span className="text-gray-400 font-mono text-xs">
                            {serverStatus.toUpperCase()}
                        </span>
                    </div>
                    <button
                        onClick={handleUploadClick}
                        disabled={isUploading}
                        className="px-6 py-2.5 bg-gray-800 border border-gray-700 rounded-lg hover:border-cyan-500/50 hover:bg-gray-700 transition-all disabled:opacity-50"
                    >
                        {isUploading ? '⏳ Uploading...' : '📄 Upload Resume'}
                    </button>
                    <button
                        onClick={handleStartDiscovery}
                        disabled={isDiscovering}
                        className="px-6 py-2.5 bg-gradient-to-r from-cyan-500 to-blue-600 text-white font-semibold rounded-lg hover:shadow-lg hover:shadow-cyan-500/25 transition-all disabled:opacity-50"
                    >
                        {isDiscovering ? '🔍 Scanning...' : '🚀 Discover Jobs'}
                    </button>
                </div>
            </header>

            {/* Platform Selection */}
            <div className="mb-8 p-6 bg-gray-800/50 backdrop-blur border border-gray-700/50 rounded-xl">
                <h3 className="text-xs font-mono text-cyan-400 uppercase tracking-widest mb-4">Target Platforms</h3>
                <div className="flex flex-wrap gap-3">
                    {platforms.map(p => (
                        <label key={p} className="flex items-center gap-2 cursor-pointer group">
                            <input
                                type="checkbox"
                                checked={selectedPlatforms.includes(p)}
                                onChange={() => togglePlatform(p)}
                                className="hidden"
                            />
                            <div className={`px-4 py-2 rounded-lg border transition-all ${selectedPlatforms.includes(p)
                                ? 'bg-cyan-500/20 border-cyan-500/50 text-cyan-400'
                                : 'bg-gray-800 border-gray-700 text-gray-500 hover:border-gray-600'}`}>
                                {p}
                            </div>
                        </label>
                    ))}
                </div>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-12">
                <StatCard title="Jobs Found" value={discoveredJobs.length} icon="🔍" />
                <StatCard title="Applications" value={appsSent} icon="📨" />
                <StatCard title="Avg Match" value={`${avgMatch}%`} icon="🎯" />
                <StatCard title="Skills Detected" value={resumeData?.skills?.length || 0} icon="💡" />
            </div>

            {/* Main Content Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-12">
                {/* Chart */}
                <div className="p-6 bg-gray-800/50 backdrop-blur border border-gray-700/50 rounded-xl">
                    <h2 className="text-lg font-semibold mb-4 flex justify-between items-center">
                        Application Insights
                        <span className="text-xs font-mono text-cyan-400 bg-cyan-400/10 px-2 py-1 rounded">LIVE</span>
                    </h2>
                    <div className="h-64">
                        <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={initialData}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#333" vertical={false} />
                                <XAxis dataKey="name" stroke="#666" fontSize={12} tickLine={false} />
                                <YAxis stroke="#666" fontSize={12} tickLine={false} />
                                <Tooltip
                                    contentStyle={{ backgroundColor: '#1a1a2e', border: '1px solid #333', borderRadius: '8px' }}
                                />
                                <Line type="monotone" dataKey="match" name="Match %" stroke="#06b6d4" strokeWidth={2} dot={{ fill: '#06b6d4', r: 3 }} />
                                <Line type="monotone" dataKey="jobs" name="Jobs" stroke="#8b5cf6" strokeWidth={2} strokeDasharray="5 5" />
                            </LineChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Activity Log */}
                <div className="p-6 bg-gray-800/50 backdrop-blur border border-gray-700/50 rounded-xl">
                    <h2 className="text-lg font-semibold mb-4">Agent Activity Log</h2>
                    <div className="space-y-3 max-h-64 overflow-y-auto">
                        {logs.map((log, idx) => (
                            <LogItem key={idx} agent={log.agent} text={log.text} time={log.time} />
                        ))}
                    </div>
                </div>
            </div>

            {/* Resume Insights */}
            {resumeData && (
                <div className="mb-12 p-6 bg-gradient-to-br from-gray-800/50 to-gray-900/50 backdrop-blur border border-cyan-500/20 rounded-xl">
                    <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
                        <span className="text-2xl">📋</span>
                        Resume: {resumeData.name}
                    </h2>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                        <div>
                            <h3 className="text-cyan-400 text-xs uppercase tracking-widest mb-3">
                                Skills ({resumeData.skills?.length || 0})
                            </h3>
                            <div className="flex flex-wrap gap-2">
                                {resumeData.skills?.slice(0, 20).map((skill, i) => (
                                    <span key={i} className="px-3 py-1 bg-gray-700/50 border border-gray-600 rounded-full text-xs">
                                        {skill}
                                    </span>
                                ))}
                                {resumeData.skills?.length > 20 && (
                                    <span className="px-3 py-1 text-gray-500 text-xs">+{resumeData.skills.length - 20} more</span>
                                )}
                            </div>
                        </div>
                        <div>
                            <h3 className="text-purple-400 text-xs uppercase tracking-widest mb-3">Experience</h3>
                            <div className="space-y-2">
                                {resumeData.experience?.slice(0, 3).map((exp, i) => (
                                    <p key={i} className="text-sm text-gray-300">{exp.role}</p>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* Jobs List */}
            {discoveredJobs.length > 0 && (
                <div ref={jobsSectionRef}>
                    <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
                        <span>💼</span> Discovered Opportunities
                    </h2>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {discoveredJobs.map((job, idx) => (
                            <JobCard
                                key={idx}
                                job={job}
                                index={idx}
                                matchResult={matchResults[idx]}
                                isMatching={matchingJobId === idx}
                                isApplying={applyingJobId === idx}
                                onMatch={() => handleMatchJob(job, idx)}
                                onApply={() => handleAutoApply(job, idx)}
                            />
                        ))}
                    </div>
                </div>
            )}

            {/* Email Prompt Modal */}
            {showEmailPrompt && (
                <Modal onClose={() => setShowEmailPrompt(false)}>
                    <h3 className="text-xl font-bold mb-4">📧 Email Required</h3>
                    <p className="text-gray-400 text-sm mb-6">Enter your email for application forms and notifications.</p>
                    <input
                        type="email"
                        placeholder="your.email@example.com"
                        className="w-full bg-gray-800 border border-gray-600 rounded-lg px-4 py-3 mb-6 focus:border-cyan-500 focus:outline-none"
                        value={userEmail}
                        onChange={(e) => setUserEmail(e.target.value)}
                        autoFocus
                    />
                    <div className="flex gap-4">
                        <button
                            onClick={() => setShowEmailPrompt(false)}
                            className="flex-1 px-4 py-2.5 border border-gray-600 rounded-lg hover:bg-gray-800 transition"
                        >
                            Cancel
                        </button>
                        <button
                            onClick={() => {
                                if (userEmail && userEmail.includes('@')) {
                                    setShowEmailPrompt(false);
                                    if (pendingJobApply) {
                                        executeAutoApply(pendingJobApply.job, pendingJobApply.index);
                                    }
                                }
                            }}
                            className="flex-1 px-4 py-2.5 bg-cyan-500 text-black font-semibold rounded-lg hover:bg-cyan-400 transition"
                        >
                            Continue
                        </button>
                    </div>
                </Modal>
            )}

            {/* Real-Time Application Modal */}
            {showApplicationModal && (
                <Modal onClose={() => applicationStatus !== 'running' && setShowApplicationModal(false)} large>
                    <div className="text-center mb-6">
                        <h3 className="text-2xl font-bold mb-2">
                            {applicationStatus === 'running' && '🤖 Applying...'}
                            {applicationStatus === 'success' && '✅ Application Submitted!'}
                            {applicationStatus === 'partial' && '⚠️ Almost Done'}
                            {applicationStatus === 'failed' && '❌ Application Failed'}
                        </h3>
                        <p className="text-gray-400">
                            {currentApplicationJob?.title} at {currentApplicationJob?.company}
                        </p>
                    </div>

                    <div className="bg-gray-800/50 rounded-lg p-4 mb-6 max-h-64 overflow-y-auto">
                        {applicationProgress.map((item, idx) => (
                            <div key={idx} className="flex items-center gap-3 py-2 border-b border-gray-700/50 last:border-0">
                                <span className={`text-lg ${item.status === 'success' ? 'text-green-400' :
                                        item.status === 'error' ? 'text-red-400' :
                                            item.status === 'warning' ? 'text-yellow-400' :
                                                'text-cyan-400'
                                    }`}>
                                    {item.status === 'success' ? '✓' :
                                        item.status === 'error' ? '✗' :
                                            item.status === 'warning' ? '!' :
                                                '○'}
                                </span>
                                <span className="text-sm text-gray-300 flex-1">{item.step}</span>
                                <span className="text-xs text-gray-500">{item.time}</span>
                            </div>
                        ))}
                        {applicationStatus === 'running' && (
                            <div className="flex items-center gap-3 py-2">
                                <div className="w-4 h-4 border-2 border-cyan-400/30 border-t-cyan-400 rounded-full animate-spin"></div>
                                <span className="text-cyan-400 text-sm animate-pulse">Processing...</span>
                            </div>
                        )}
                    </div>

                    {applicationStatus === 'success' && (
                        <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-4 mb-6">
                            <p className="text-green-400 text-sm">
                                ✓ Email notification sent to <strong>{userEmail}</strong>
                            </p>
                        </div>
                    )}

                    {applicationStatus !== 'running' && (
                        <button
                            onClick={() => setShowApplicationModal(false)}
                            className="w-full py-3 bg-gray-700 hover:bg-gray-600 rounded-lg font-semibold transition"
                        >
                            Close
                        </button>
                    )}
                </Modal>
            )}
        </div>
    );
}

function StatCard({ title, value, icon }) {
    return (
        <div className="p-6 bg-gray-800/50 backdrop-blur border border-gray-700/50 rounded-xl">
            <div className="flex items-center justify-between">
                <div>
                    <p className="text-gray-500 text-sm">{title}</p>
                    <h3 className="text-3xl font-bold mt-1">{value}</h3>
                </div>
                <span className="text-3xl opacity-50">{icon}</span>
            </div>
        </div>
    );
}

function LogItem({ agent, text, time }) {
    return (
        <div className="flex gap-3 text-sm py-1">
            <span className="text-cyan-400 font-mono whitespace-nowrap">[{agent}]</span>
            <span className="text-gray-300 flex-1">{text}</span>
            {time && <span className="text-gray-600 text-xs">{time}</span>}
        </div>
    );
}

function JobCard({ job, index, matchResult, isMatching, isApplying, onMatch, onApply }) {
    const score = matchResult?.match_score || matchResult?.ats_score;

    return (
        <div className="relative p-5 bg-gray-800/50 backdrop-blur border border-gray-700/50 rounded-xl hover:border-cyan-500/30 transition-all group">
            {score >= 75 && (
                <div className="absolute -top-2 -right-2 bg-gradient-to-r from-cyan-500 to-blue-500 text-black text-[10px] font-bold px-2 py-0.5 rounded-full shadow-lg">
                    TOP MATCH
                </div>
            )}

            <h3 className="text-lg font-semibold mb-1 group-hover:text-cyan-400 transition">{job.title}</h3>
            <p className="text-gray-500 text-sm mb-4">{job.company}</p>
            <p className="text-xs text-gray-600 mb-4">{job.platform}</p>

            {isApplying && (
                <div className="absolute inset-0 bg-black/80 backdrop-blur-sm flex flex-col items-center justify-center rounded-xl z-10">
                    <div className="w-10 h-10 border-2 border-cyan-400/30 border-t-cyan-400 rounded-full animate-spin mb-3"></div>
                    <p className="text-cyan-400 text-sm animate-pulse">Applying...</p>
                </div>
            )}

            <div className="space-y-3">
                {score ? (
                    <div className="bg-gray-900/50 p-3 rounded-lg border border-gray-700/50">
                        <div className="flex justify-between items-center mb-2">
                            <span className="text-xs text-gray-500">Match Score</span>
                            <span className={`text-lg font-bold ${score >= 70 ? 'text-green-400' : score >= 50 ? 'text-yellow-400' : 'text-red-400'}`}>
                                {score}%
                            </span>
                        </div>
                        {matchResult?.explanations?.slice(0, 2).map((exp, i) => (
                            <p key={i} className="text-[11px] text-gray-500 leading-tight">• {exp}</p>
                        ))}
                        <button
                            onClick={onApply}
                            disabled={isApplying}
                            className="w-full mt-3 py-2 bg-gradient-to-r from-cyan-500 to-blue-600 text-white text-sm font-semibold rounded-lg hover:shadow-lg hover:shadow-cyan-500/25 transition disabled:opacity-50"
                        >
                            🚀 Auto-Apply Now
                        </button>
                    </div>
                ) : (
                    <button
                        onClick={onMatch}
                        disabled={isMatching}
                        className="w-full py-2.5 bg-gray-700/50 hover:bg-gray-600/50 border border-gray-600 rounded-lg text-sm font-medium transition disabled:opacity-50"
                    >
                        {isMatching ? '⏳ Analyzing...' : '🎯 Analyze Match'}
                    </button>
                )}

                <a
                    href={job.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="block text-center text-xs text-cyan-400 hover:underline"
                >
                    View on {job.platform} →
                </a>
            </div>
        </div>
    );
}

function Modal({ children, onClose, large }) {
    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4" onClick={onClose}>
            <div
                className={`bg-gray-900 border border-gray-700 rounded-2xl p-6 ${large ? 'max-w-lg' : 'max-w-md'} w-full shadow-2xl`}
                onClick={e => e.stopPropagation()}
            >
                {children}
            </div>
        </div>
    );
}
