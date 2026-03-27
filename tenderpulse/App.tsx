
import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import Dashboard from './components/Dashboard';
import TemplateManager from './components/TemplateManager';
import TenderList from './components/TenderList';
import UserProfile from './components/UserProfile';
import AuthScreen from './components/AuthScreen';
import { mockApi } from './services/api';

const App: React.FC = () => {
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(mockApi.isAuthenticated());
  const [activeTab, setActiveTab] = useState('dashboard');
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [templateCount, setTemplateCount] = useState(0);

  useEffect(() => {
    if (!isAuthenticated) return;

    const checkApi = async () => {
      try {
        const templates = await mockApi.getTemplates();
        setTemplateCount(templates.length);
        setApiOnline(true);
      } catch (e) {
        setApiOnline(false);
      }
    };
    checkApi();
    const interval = setInterval(checkApi, 30000);
    return () => clearInterval(interval);
  }, [isAuthenticated]);

  const tabNames: Record<string, string> = {
    dashboard: 'Панель управления',
    templates: 'Шаблоны',
    tenders: 'Тендеры',
    profile: 'Личный кабинет'
  };

  const handleAuthSuccess = () => {
    setIsAuthenticated(true);
  };

  if (!isAuthenticated) {
    return <AuthScreen onAuthSuccess={handleAuthSuccess} />;
  }

  const renderContent = () => {
    switch (activeTab) {
      case 'dashboard': return <Dashboard />;
      case 'templates': return <TemplateManager />;
      case 'tenders': return <TenderList />;
      case 'profile': return <UserProfile />;
      default: return <Dashboard />;
    }
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} templateCount={templateCount} />
      <main className="flex-1 ml-72 min-h-screen transition-all duration-300">
        <header className="h-16 bg-white border-b border-slate-200 flex items-center justify-between px-8 sticky top-0 z-40">
           <div className="flex items-center gap-2 text-slate-400 text-sm">
             <i className="fas fa-home"></i>
             <i className="fas fa-chevron-right text-[10px]"></i>
             <span className="capitalize font-medium text-slate-600">{tabNames[activeTab]}</span>
           </div>
           <div className="flex items-center gap-6">
             <div className="flex items-center gap-2">
               <div className={`w-2 h-2 rounded-full ${apiOnline === null ? 'bg-slate-300' : apiOnline ? 'bg-emerald-500' : 'bg-rose-500'}`}></div>
               <span className="text-[10px] font-black uppercase tracking-widest text-slate-400">
                 Система: {apiOnline === null ? 'Проверка' : apiOnline ? 'Онлайн' : 'Оффлайн'}
               </span>
             </div>
           </div>
        </header>
        {renderContent()}
      </main>
    </div>
  );
};

export default App;
