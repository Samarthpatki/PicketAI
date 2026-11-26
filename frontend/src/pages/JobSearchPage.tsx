import React, { useEffect, useState } from 'react';
import {
  Building2,
  Briefcase,
  CheckCircle2,
  Plus,
  Trash2,
  Search,
  Sparkles,
  ExternalLink,
  AlertCircle,
  Send,
  FileDown,
  Layers,
  X,
  Zap,
  SkipForward,
} from 'lucide-react';
import { apiClient } from '../api/client';

type SubTab = 'companies' | 'jobs' | 'applications';

interface TargetCompany {
  id: string;
  name: string;
  careers_url: string;
  ats_type: string;
  industry?: string;
  priority: string;
  status: string;
  jobs_found_count: number;
  matched_jobs_count: number;
  last_scanned_at?: string;
  error_message?: string;
}

interface DiscoveredJob {
  id: string;
  company_id: string;
  company_name: string;
  title: string;
  location: string;
  department?: string;
  job_url: string;
  ats_type: string;
  description_preview: string;
  match_score: number;
  recommended_resume: string;
  matched_skills: string[];
  missing_skills: string[];
  fit_summary: string;
  status: string;
}

interface JobApplication {
  id: string;
  job_id: string;
  company_name: string;
  job_title: string;
  job_url: string;
  recommended_resume: string;
  tailored_latex: string;
  pdf_available: boolean;
  screening_answers: Record<string, string>;
  submission_mode: string;
  status: string;
  status_reason?: string;
  applied_at: string;
}

interface SkillBridgeData {
  job_id: string;
  job_title: string;
  missing_skills: string[];
  transferable_angles: string[];
  upskill_plan: { skill: string; action: string }[];
  resume_positioning_tip: string;
}

export const JobSearchPage: React.FC = () => {
  const [subTab, setSubTab] = useState<SubTab>('companies');

  // Companies state
  const [companies, setCompanies] = useState<TargetCompany[]>([]);
  const [companyName, setCompanyName] = useState('');
  const [careersUrl, setCareersUrl] = useState('');
  const [bulkText, setBulkText] = useState('');
  const [showBulkModal, setShowBulkModal] = useState(false);
  const [scanningId, setScanningId] = useState<string | null>(null);
  const [isScanningAll, setIsScanningAll] = useState(false);

  // Jobs state
  const [jobs, setJobs] = useState<DiscoveredJob[]>([]);
  const [minScore, setMinScore] = useState<number>(60);
  const [roleFilter, setRoleFilter] = useState<string>('');
  const [companyFilter, setCompanyFilter] = useState<string>('');
  const [selectedJobIds, setSelectedJobIds] = useState<string[]>([]);
  const [applyingJobId, setApplyingJobId] = useState<string | null>(null);
  const [isApplyingAll, setIsApplyingAll] = useState(false);

  // Applications state
  const [applications, setApplications] = useState<JobApplication[]>([]);
  const [selectedApp, setSelectedApp] = useState<JobApplication | null>(null);

  // Skill Bridge modal
  const [skillBridge, setSkillBridge] = useState<SkillBridgeData | null>(null);
  const [loadingBridgeId, setLoadingBridgeId] = useState<string | null>(null);

  // Feedback banner
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const fetchCompanies = async () => {
    try {
      const res = await apiClient.get('/jobs/companies');
      setCompanies(res.data || []);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchJobs = async () => {
    try {
      const params = new URLSearchParams();
      params.set('min_score', String(minScore));
      if (roleFilter) params.set('recommended_resume', roleFilter);
      if (companyFilter) params.set('company_id', companyFilter);
      const res = await apiClient.get(`/jobs?${params.toString()}`);
      setJobs(res.data || []);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchApplications = async () => {
    try {
      const res = await apiClient.get('/jobs/applications');
      setApplications(res.data || []);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchCompanies();
    fetchJobs();
    fetchApplications();
  }, []);

  useEffect(() => {
    fetchJobs();
  }, [minScore, roleFilter, companyFilter]);

  const handleAddCompany = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!companyName.trim() || !careersUrl.trim()) return;
    setBanner(null);
    try {
      await apiClient.post('/jobs/companies', {
        name: companyName.trim(),
        careers_url: careersUrl.trim(),
      });
      setCompanyName('');
      setCareersUrl('');
      setBanner({ type: 'success', text: `Added ${companyName} to target watchlist.` });
      fetchCompanies();
    } catch (err: any) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Failed to add company.' });
    }
  };

  const handleBulkAdd = async () => {
    const lines = bulkText
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean);
    const parsed = lines
      .map((line) => {
        const parts = line.split(/[|,]/).map((p) => p.trim());
        if (parts.length >= 2) {
          return { name: parts[0], careers_url: parts[1] };
        }
        return null;
      })
      .filter(Boolean);

    if (parsed.length === 0) {
      setBanner({ type: 'error', text: 'Use format: Company Name | https://careers-url' });
      return;
    }

    try {
      await apiClient.post('/jobs/companies', { companies: parsed });
      setBulkText('');
      setShowBulkModal(false);
      setBanner({ type: 'success', text: `Added ${parsed.length} target companies.` });
      fetchCompanies();
    } catch (err: any) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Bulk import failed.' });
    }
  };

  const handleLoad50Companies = async () => {
    setBanner(null);
    try {
      const res = await apiClient.post('/jobs/companies/seed-defaults');
      setBanner({
        type: 'success',
        text: `Loaded ${res.data.added} new companies (${res.data.total} total in watchlist).`,
      });
      fetchCompanies();
    } catch (err: any) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Failed to load default companies.' });
    }
  };

  const handleDeleteCompany = async (id: string) => {
    try {
      await apiClient.delete(`/jobs/companies/${id}`);
      fetchCompanies();
      fetchJobs();
    } catch (e) {
      console.error(e);
    }
  };

  const handleScanCompany = async (id: string, name: string) => {
    setScanningId(id);
    setBanner(null);
    try {
      const res = await apiClient.post(`/jobs/companies/${id}/scan`);
      setBanner({
        type: 'success',
        text: `Scanned ${name}: ${res.data.matched_jobs_count} relevant roles extracted & scored.`,
      });
      await fetchCompanies();
      await fetchJobs();
    } catch (err: any) {
      setBanner({
        type: 'error',
        text: err.response?.data?.detail || `Failed to scan ${name}.`,
      });
      fetchCompanies();
    } finally {
      setScanningId(null);
    }
  };

  const handleScanAll = async () => {
    setIsScanningAll(true);
    setBanner(null);
    try {
      const res = await apiClient.post('/jobs/scan-all');
      setBanner({
        type: 'success',
        text: `Completed scan across ${res.data.scanned} target companies.`,
      });
      await fetchCompanies();
      await fetchJobs();
      setSubTab('jobs');
    } catch (err: any) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Batch scan failed.' });
    } finally {
      setIsScanningAll(false);
    }
  };

  const handleApplySingle = async (job: DiscoveredJob) => {
    setApplyingJobId(job.id);
    setBanner(null);
    try {
      const res = await apiClient.post(`/jobs/${job.id}/apply?auto_submit=true`);
      setBanner({
        type: 'success',
        text: `${job.title} at ${job.company_name}: ${res.data.status_reason}`,
      });
      await fetchJobs();
      await fetchApplications();
    } catch (err: any) {
      setBanner({
        type: 'error',
        text: err.response?.data?.detail || `Application failed for ${job.title}.`,
      });
    } finally {
      setApplyingJobId(null);
    }
  };

  const handleApplyAll = async () => {
    setIsApplyingAll(true);
    setBanner(null);
    try {
      const payload =
        selectedJobIds.length > 0
          ? { job_ids: selectedJobIds, min_score: minScore, auto_submit: true }
          : { min_score: minScore, auto_submit: true };
      const res = await apiClient.post('/jobs/apply-all', payload);
      setBanner({
        type: 'success',
        text: `Batch Apply finished: ${res.data.processed} processed (${res.data.applied} applied, ${res.data.action_required} ready for final review).`,
      });
      setSelectedJobIds([]);
      await fetchJobs();
      await fetchApplications();
      setSubTab('applications');
    } catch (err: any) {
      setBanner({ type: 'error', text: err.response?.data?.detail || 'Batch apply failed.' });
    } finally {
      setIsApplyingAll(false);
    }
  };

  const handleSkipJob = async (jobId: string) => {
    try {
      await apiClient.patch(`/jobs/${jobId}/status`, { status: 'skipped' });
      fetchJobs();
    } catch (e) {
      console.error(e);
    }
  };

  const handleSkillBridge = async (jobId: string) => {
    setLoadingBridgeId(jobId);
    setBanner(null);
    try {
      const res = await apiClient.post(`/jobs/${jobId}/skill-bridge`);
      setSkillBridge(res.data);
    } catch (err: any) {
      setBanner({
        type: 'error',
        text: err.response?.data?.detail || 'Failed to generate skill gap bridge.',
      });
    } finally {
      setLoadingBridgeId(null);
    }
  };

  const toggleJobSelect = (id: string) => {
    setSelectedJobIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const downloadPdf = async (appId: string, filename: string) => {
    try {
      const res = await apiClient.get(`/jobs/applications/${appId}/resume-pdf`, {
        responseType: 'blob',
      });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setBanner({ type: 'error', text: 'PDF file unavailable for this application.' });
    }
  };

  const statusBadge = (st: string) => {
    const map: Record<string, string> = {
      applied: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      completed: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      action_required: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
      scanning: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
      tailoring: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
      new: 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20',
      skipped: 'bg-slate-800 text-slate-400 border-slate-700',
      failed: 'bg-red-500/10 text-red-400 border-red-500/20',
      error: 'bg-red-500/10 text-red-400 border-red-500/20',
    };
    return map[st] || 'bg-slate-800 text-slate-300 border-slate-700';
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      {/* Feedback Banner */}
      {banner && (
        <div
          className={`p-4 rounded-xl border text-xs flex items-center justify-between ${banner.type === 'success'
              ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-400'
              : 'bg-red-500/10 border-red-500/20 text-red-400'
            }`}
        >
          <div className="flex items-center gap-2">
            {banner.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 shrink-0" />
            ) : (
              <AlertCircle className="w-4 h-4 shrink-0" />
            )}
            <span>{banner.text}</span>
          </div>
          <button onClick={() => setBanner(null)} className="hover:underline cursor-pointer">
            Dismiss
          </button>
        </div>
      )}

      {/* Sub-navigation Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-border pb-4">
        <div className="flex bg-surface border border-border rounded-xl p-1 gap-1">
          {[
            { id: 'companies' as SubTab, label: `Target Companies (${companies.length})`, icon: Building2 },
            { id: 'jobs' as SubTab, label: `Matched Jobs (${jobs.length})`, icon: Briefcase },
            { id: 'applications' as SubTab, label: `Application Tracker (${applications.length})`, icon: Layers },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = subTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setSubTab(tab.id)}
                className={`px-4 py-2 rounded-lg text-xs font-medium flex items-center gap-2 transition-all cursor-pointer ${active
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-400 hover:text-white hover:bg-surface-hover'
                  }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        {subTab === 'companies' && companies.length > 0 && (
          <button
            onClick={handleScanAll}
            disabled={isScanningAll}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-medium flex items-center gap-2 shadow-lg shadow-blue-500/20 disabled:opacity-50 cursor-pointer"
          >
            <Search className={`w-3.5 h-3.5 ${isScanningAll ? 'animate-spin' : ''}`} />
            <span>{isScanningAll ? 'Scanning All Portals...' : 'Scan All Career Pages'}</span>
          </button>
        )}

        {subTab === 'jobs' && jobs.length > 0 && (
          <button
            onClick={handleApplyAll}
            disabled={isApplyingAll}
            className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium flex items-center gap-2 shadow-lg shadow-emerald-500/20 disabled:opacity-50 cursor-pointer"
          >
            <Zap className="w-3.5 h-3.5" />
            <span>
              {isApplyingAll
                ? 'Running Batch Apply...'
                : selectedJobIds.length > 0
                  ? `Apply Selected (${selectedJobIds.length})`
                  : `Apply All Matching (≥ ${minScore}%)`}
            </span>
          </button>
        )}
      </div>

      {/* TAB 1: TARGET COMPANIES */}
      {subTab === 'companies' && (
        <div className="space-y-6">
          {/* Add Company Form */}
          <div className="rounded-xl border border-border bg-surface p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-sm font-semibold text-white">Add Target Company Career Page</h3>
                <p className="text-xs text-slate-400">
                  Supports Greenhouse, Lever, Ashby, Workday, and custom company career URLs.
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleLoad50Companies}
                  className="px-3 py-1.5 rounded-lg border border-blue-500/30 bg-blue-600/15 hover:bg-blue-600/25 text-xs text-blue-400 font-medium cursor-pointer"
                >
                  + Load 50 Top Companies
                </button>
                <button
                  type="button"
                  onClick={() => setShowBulkModal(true)}
                  className="px-3 py-1.5 rounded-lg border border-border bg-slate-900 hover:border-slate-600 text-xs text-slate-300 cursor-pointer"
                >
                  Bulk Paste Companies
                </button>
              </div>
            </div>

            <form onSubmit={handleAddCompany} className="grid grid-cols-1 md:grid-cols-12 gap-3">
              <input
                type="text"
                required
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="Company Name (e.g. TCS, Anthropic)"
                className="md:col-span-4 bg-slate-900 border border-border rounded-lg px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
              />
              <input
                type="text"
                required
                value={careersUrl}
                onChange={(e) => setCareersUrl(e.target.value)}
                placeholder="tcs.com, wipro.com, or boards.greenhouse.io/anthropic"
                className="md:col-span-6 bg-slate-900 border border-border rounded-lg px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
              />
              <button
                type="submit"
                className="md:col-span-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg px-4 py-2.5 text-xs font-medium flex items-center justify-center gap-1.5 cursor-pointer"
              >
                <Plus className="w-4 h-4" />
                <span>Add Company</span>
              </button>
            </form>
          </div>

          {/* Companies Grid */}
          {companies.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border p-12 text-center text-slate-400 text-xs">
              No target companies added yet. Add a company career page above to begin automated job discovery.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {companies.map((c) => (
                <div
                  key={c.id}
                  className="rounded-xl border border-border bg-surface p-5 flex flex-col justify-between space-y-4 hover:border-slate-700 transition-all"
                >
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                        {c.ats_type}
                      </span>
                      <span
                        className={`text-[10px] font-medium uppercase px-2 py-0.5 rounded-full border ${statusBadge(
                          c.status
                        )}`}
                      >
                        {c.status}
                      </span>
                    </div>
                    <h4 className="text-base font-bold text-white mb-1">{c.name}</h4>
                    <a
                      href={c.careers_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-xs text-blue-400 hover:underline flex items-center gap-1 truncate"
                    >
                      <span className="truncate">{c.careers_url}</span>
                      <ExternalLink className="w-3 h-3 shrink-0" />
                    </a>
                    {c.error_message && (
                      <p className="mt-2 text-[11px] text-red-400 line-clamp-2">{c.error_message}</p>
                    )}
                  </div>

                  <div className="pt-3 border-t border-border/60 flex items-center justify-between">
                    <div className="text-xs text-slate-400">
                      <span className="text-white font-semibold">{c.matched_jobs_count}</span> matched roles
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleScanCompany(c.id, c.name)}
                        disabled={scanningId === c.id}
                        className="px-3 py-1.5 rounded-lg bg-blue-600/15 hover:bg-blue-600/25 text-blue-400 border border-blue-500/30 text-xs font-medium flex items-center gap-1.5 disabled:opacity-50 cursor-pointer"
                      >
                        <Search className={`w-3.5 h-3.5 ${scanningId === c.id ? 'animate-spin' : ''}`} />
                        <span>{scanningId === c.id ? 'Scanning...' : 'Scan Jobs'}</span>
                      </button>
                      <button
                        onClick={() => handleDeleteCompany(c.id)}
                        className="p-1.5 rounded-lg text-slate-500 hover:text-red-400 hover:bg-red-500/10 cursor-pointer"
                        title="Remove company"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: MATCHED JOBS */}
      {subTab === 'jobs' && (
        <div className="space-y-5">
          {/* Filter Bar */}
          <div className="rounded-xl border border-border bg-surface p-4 flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-3">
              <label className="text-xs text-slate-300 font-medium">
                Min Match: <span className="text-blue-400 font-mono">{minScore}%</span>
              </label>
              <input
                type="range"
                min={0}
                max={95}
                step={5}
                value={minScore}
                onChange={(e) => setMinScore(Number(e.target.value))}
                className="w-32 accent-blue-500 cursor-pointer"
              />
            </div>

            <select
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
              className="bg-slate-900 border border-border rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none"
            >
              <option value="">All Tracks</option>
              <option value="ai">AI & Systems</option>
              <option value="fullstack">Full-Stack</option>
              <option value="mobile">Mobile</option>
              <option value="master">Master</option>
            </select>

            <select
              value={companyFilter}
              onChange={(e) => setCompanyFilter(e.target.value)}
              className="bg-slate-900 border border-border rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none"
            >
              <option value="">All Companies</option>
              {companies.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>

          {jobs.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border p-12 text-center text-slate-400 text-xs">
              No matched jobs found for current filters. Scan a target company or lower the minimum match score.
            </div>
          ) : (
            <div className="space-y-4">
              {jobs.map((job) => (
                <div
                  key={job.id}
                  className="rounded-xl border border-border bg-surface p-6 hover:border-slate-700 transition-all space-y-4"
                >
                  <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
                    <div className="flex items-start gap-3">
                      <input
                        type="checkbox"
                        checked={selectedJobIds.includes(job.id)}
                        onChange={() => toggleJobSelect(job.id)}
                        className="mt-1.5 w-4 h-4 accent-blue-600 rounded cursor-pointer"
                      />
                      <div>
                        <div className="flex flex-wrap items-center gap-2 mb-1">
                          <span className="text-xs font-semibold text-blue-400">{job.company_name}</span>
                          <span className="text-slate-600">•</span>
                          <span className="text-xs text-slate-400">{job.location}</span>
                          <span className="text-[10px] uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700 font-mono">
                            Track: {job.recommended_resume}
                          </span>
                          <span
                            className={`text-[10px] uppercase px-2 py-0.5 rounded-full border ${statusBadge(
                              job.status
                            )}`}
                          >
                            {job.status.replace('_', ' ')}
                          </span>
                        </div>
                        <h4 className="text-base font-bold text-white flex items-center gap-2">
                          <span>{job.title}</span>
                          <a
                            href={job.job_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-slate-500 hover:text-blue-400"
                            title="Open official job posting"
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                          </a>
                        </h4>
                        <p className="text-xs text-slate-300 mt-1.5 leading-relaxed">{job.fit_summary}</p>
                      </div>
                    </div>

                    {/* Match Score & Actions */}
                    <div className="flex items-center gap-3 shrink-0">
                      <div
                        className={`px-3 py-1.5 rounded-lg border text-xs font-bold font-mono ${job.match_score >= 80
                            ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                            : job.match_score >= 60
                              ? 'bg-blue-500/10 text-blue-400 border-blue-500/30'
                              : 'bg-amber-500/10 text-amber-400 border-amber-500/30'
                          }`}
                      >
                        {job.match_score}% Match
                      </div>

                      <button
                        onClick={() => handleApplySingle(job)}
                        disabled={applyingJobId === job.id || job.status === 'applied'}
                        className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-medium flex items-center gap-1.5 disabled:opacity-50 cursor-pointer"
                      >
                        <Send className="w-3.5 h-3.5" />
                        <span>
                          {applyingJobId === job.id
                            ? 'Applying...'
                            : job.status === 'applied'
                              ? 'Applied'
                              : 'Apply'}
                        </span>
                      </button>

                      {job.status === 'new' && (
                        <button
                          onClick={() => handleSkipJob(job.id)}
                          className="p-2 rounded-lg border border-border text-slate-400 hover:text-white hover:bg-surface-hover cursor-pointer"
                          title="Skip role"
                        >
                          <SkipForward className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>
                  </div>

                  {/* Skills & Skill Gap Bridge */}
                  <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-border/60">
                    <div className="flex flex-wrap items-center gap-1.5">
                      {job.matched_skills.slice(0, 6).map((s) => (
                        <span
                          key={s}
                          className="text-[11px] px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                        >
                          ✓ {s}
                        </span>
                      ))}
                      {job.missing_skills.slice(0, 4).map((s) => (
                        <span
                          key={s}
                          className="text-[11px] px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20"
                        >
                          + {s}
                        </span>
                      ))}
                    </div>

                    {job.missing_skills.length > 0 && (
                      <button
                        onClick={() => handleSkillBridge(job.id)}
                        disabled={loadingBridgeId === job.id}
                        className="px-3 py-1 rounded-lg bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 border border-amber-500/25 text-xs font-medium flex items-center gap-1.5 cursor-pointer"
                      >
                        <Sparkles className="w-3.5 h-3.5" />
                        <span>
                          {loadingBridgeId === job.id ? 'Analyzing Gap...' : 'Bridge Skill Gap'}
                        </span>
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: APPLICATION TRACKER */}
      {subTab === 'applications' && (
        <div className="space-y-4">
          {applications.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border p-12 text-center text-slate-400 text-xs">
              No applications submitted yet. Click Apply or Apply All on matched jobs to start.
            </div>
          ) : (
            applications.map((app) => (
              <div
                key={app.id}
                className="rounded-xl border border-border bg-surface p-5 flex flex-col md:flex-row md:items-center justify-between gap-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-blue-400">{app.company_name}</span>
                    <span
                      className={`text-[10px] uppercase px-2 py-0.5 rounded-full border ${statusBadge(
                        app.status
                      )}`}
                    >
                      {app.status.replace('_', ' ')}
                    </span>
                    <span className="text-[10px] text-slate-500 font-mono">
                      Track: {app.recommended_resume.toUpperCase()}
                    </span>
                  </div>
                  <h4 className="text-sm font-bold text-white">{app.job_title}</h4>
                  {app.status_reason && (
                    <p className="text-xs text-slate-400">{app.status_reason}</p>
                  )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  {app.pdf_available && (
                    <button
                      onClick={() =>
                        downloadPdf(app.id, `${app.company_name}_${app.job_title}_Resume.pdf`)
                      }
                      className="px-3 py-1.5 rounded-lg bg-emerald-600/15 hover:bg-emerald-600/25 text-emerald-400 border border-emerald-500/30 text-xs font-medium flex items-center gap-1.5 cursor-pointer"
                    >
                      <FileDown className="w-3.5 h-3.5" />
                      <span>Download PDF</span>
                    </button>
                  )}
                  <button
                    onClick={() => setSelectedApp(app)}
                    className="px-3 py-1.5 rounded-lg border border-border bg-slate-900 hover:bg-slate-800 text-xs text-slate-200 cursor-pointer"
                  >
                    View Resume & Answers
                  </button>
                  <a
                    href={app.job_url}
                    target="_blank"
                    rel="noreferrer"
                    className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-medium flex items-center gap-1"
                  >
                    <span>Portal</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Bulk Paste Modal */}
      {showBulkModal && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-6">
          <div className="bg-surface border border-border rounded-2xl w-full max-w-xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-white">Bulk Add Target Companies</h3>
              <button onClick={() => setShowBulkModal(false)} className="text-slate-400 hover:text-white cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-slate-400">
              Enter one company per line in the format: <code className="text-blue-400">Company Name | Career URL</code>
            </p>
            <textarea
              rows={7}
              value={bulkText}
              onChange={(e) => setBulkText(e.target.value)}
              placeholder={`Anthropic | https://boards.greenhouse.io/anthropic\nOpenAI | https://openai.com/careers\nVercel | https://vercel.com/careers`}
              className="w-full bg-slate-950 border border-border rounded-lg p-3 text-xs text-white font-mono focus:outline-none focus:border-blue-500"
            />
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setShowBulkModal(false)}
                className="px-4 py-2 rounded-lg border border-border text-xs text-slate-300 cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={handleBulkAdd}
                className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs text-white font-medium cursor-pointer"
              >
                Import Companies
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Skill Gap Bridge Modal */}
      {skillBridge && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-6">
          <div className="bg-surface border border-border rounded-2xl w-full max-w-2xl max-h-[85vh] overflow-auto p-6 space-y-5">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div>
                <h3 className="text-base font-bold text-white flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-amber-400" />
                  Skill Gap Bridge: {skillBridge.job_title}
                </h3>
                <p className="text-xs text-slate-400">
                  Missing Skills: {skillBridge.missing_skills.join(', ')}
                </p>
              </div>
              <button onClick={() => setSkillBridge(null)} className="text-slate-400 hover:text-white cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-4 text-xs">
              <div>
                <h4 className="font-semibold text-emerald-400 mb-2">Transferable Experience from Your Projects</h4>
                <ul className="space-y-1.5 text-slate-300 list-disc pl-4">
                  {skillBridge.transferable_angles.map((a, i) => (
                    <li key={i}>{a}</li>
                  ))}
                </ul>
              </div>

              <div>
                <h4 className="font-semibold text-blue-400 mb-2">Rapid Upskill Action Plan (30-60 min)</h4>
                <div className="space-y-2">
                  {skillBridge.upskill_plan.map((item, i) => (
                    <div key={i} className="p-3 rounded-lg bg-slate-900 border border-border">
                      <span className="font-semibold text-white">{item.skill}: </span>
                      <span className="text-slate-300">{item.action}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="p-3 rounded-lg bg-blue-500/10 border border-blue-500/20 text-blue-300">
                <span className="font-semibold">Resume Positioning Tip: </span>
                {skillBridge.resume_positioning_tip}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Application Package Viewer Modal */}
      {selectedApp && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-6">
          <div className="bg-surface border border-border rounded-2xl w-full max-w-4xl max-h-[85vh] flex flex-col">
            <div className="p-5 border-b border-border flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-white">
                  {selectedApp.job_title} — {selectedApp.company_name}
                </h3>
                <p className="text-xs text-slate-400">{selectedApp.status_reason}</p>
              </div>
              <button onClick={() => setSelectedApp(null)} className="text-slate-400 hover:text-white cursor-pointer">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-6 overflow-auto space-y-5 text-xs">
              <div>
                <h4 className="font-semibold text-blue-400 mb-2">Generated Screening Answers</h4>
                <div className="space-y-2">
                  {Object.entries(selectedApp.screening_answers).map(([k, v]) => (
                    <div key={k} className="p-3 rounded-lg bg-slate-900 border border-border">
                      <div className="font-semibold text-white capitalize mb-1">{k.replace(/_/g, ' ')}</div>
                      <div className="text-slate-300">{v}</div>
                    </div>
                  ))}
                </div>
              </div>
              <div>
                <h4 className="font-semibold text-emerald-400 mb-2">Tailored Resume Source</h4>
                <pre className="p-4 rounded-lg bg-slate-950 border border-border text-slate-300 font-mono overflow-auto max-h-80">
                  {selectedApp.tailored_latex}
                </pre>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
