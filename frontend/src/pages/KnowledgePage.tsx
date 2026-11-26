import React, { useEffect, useState } from 'react';
import { Database, Search, CheckCircle2 } from 'lucide-react';
import { apiClient } from '../api/client';

export const KnowledgePage: React.FC = () => {
  const [query, setQuery] = useState('');
  const [artifacts, setArtifacts] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  const fetchArtifacts = async (searchTerm = '') => {
    setIsLoading(true);
    try {
      const res = await apiClient.get(`/context/search?q=${encodeURIComponent(searchTerm)}&limit=20`);
      setArtifacts(res.data?.results || []);
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchArtifacts();
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    fetchArtifacts(query);
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Database className="w-5 h-5 text-blue-400" />
            Enterprise Knowledge Assets
          </h2>
          <p className="text-xs text-slate-400">
            Central repository of verified career milestones, technical case studies, and core documents.
          </p>
        </div>

        <form onSubmit={handleSearch} className="flex items-center gap-2 max-w-md w-full">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search skills, projects, metrics..."
              className="w-full bg-slate-900 border border-border rounded-lg pl-9 pr-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-medium transition-colors cursor-pointer"
          >
            Search
          </button>
        </form>
      </div>

      {isLoading ? (
        <div className="py-20 flex justify-center">
          <div className="w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {artifacts.map((item) => (
            <div
              key={item.id}
              className="rounded-xl border border-border bg-surface p-5 flex flex-col justify-between hover:border-slate-700 transition-all"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20 uppercase tracking-wider">
                    {item.category}
                  </span>
                  <span className="text-[11px] text-slate-400">
                    {item.metadata?.format ? 'Master Template' : 'Verified Record'}
                  </span>
                </div>
                <h3 className="text-sm font-bold text-white mb-2">{item.title}</h3>
                <p className="text-xs text-slate-400 leading-relaxed line-clamp-4">
                  {item.preview}
                </p>
              </div>

              <div className="pt-4 mt-4 border-t border-border/60 flex items-center justify-between text-[11px] text-slate-400">
                <span className="text-slate-400 font-mono text-[10px]">Record ID: {item.id.slice(-6)}</span>
                <span className="text-emerald-400 flex items-center gap-1 font-medium">
                  <CheckCircle2 className="w-3 h-3" /> Synchronized
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
