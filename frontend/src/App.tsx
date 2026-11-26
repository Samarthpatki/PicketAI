import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Sidebar, type NavTab } from './components/Sidebar';
import { Header } from './components/Header';
import { AuthPage } from './pages/AuthPage';
import { DashboardPage } from './pages/DashboardPage';
import { JobSearchPage } from './pages/JobSearchPage';
import { KnowledgePage } from './pages/KnowledgePage';
import { ResumeTailorPage } from './pages/ResumeTailorPage';
import { ColdOutreachPage } from './pages/ColdOutreachPage';
import { AgentChatPage } from './pages/AgentChatPage';

const AppContent: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const [activeTab, setActiveTab] = useState<NavTab>('dashboard');

  if (!isAuthenticated) {
    return <AuthPage />;
  }

  return (
    <div className="flex min-h-screen bg-background text-slate-100 font-sans">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
      <div className="flex-1 flex flex-col min-w-0">
        <Header activeTab={activeTab} />
        <main className="flex-1 overflow-auto">
          {activeTab === 'dashboard' && <DashboardPage setActiveTab={setActiveTab} />}
          {activeTab === 'jobs' && <JobSearchPage />}
          {activeTab === 'knowledge' && <KnowledgePage />}
          {activeTab === 'resume' && <ResumeTailorPage />}
          {activeTab === 'outreach' && <ColdOutreachPage />}
          {activeTab === 'chat' && <AgentChatPage />}
        </main>
      </div>
    </div>
  );
};

export function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}

export default App;
