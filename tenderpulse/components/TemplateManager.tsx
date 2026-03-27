
import React, { useState, useEffect } from 'react';
import { mockApi } from '../services/api';
import { Template } from '../types';

const TemplateManager: React.FC = () => {
  const [templates, setTemplates] = useState<Template[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [actionLoading, setActionLoading] = useState<number | null>(null);
  const [runAllLoading, setRunAllLoading] = useState(false);

  const [editingTemplate, setEditingTemplate] = useState<Template | null>(null);
  const [formData, setFormData] = useState({ name: '', url: '' });

  const loadData = async (showGlobalLoader = false) => {
    if (showGlobalLoader) setLoading(true);
    setError(null);
    try {
      const data = await mockApi.getTemplates();
      setTemplates(data || []);
    } catch (err) {
      setError("Не удается подключиться к серверу");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(true);
  }, []);

  const handleRun = async (id: number) => {
    setActionLoading(id);
    try {
      await mockApi.runPipeline(id);
      alert('Сбор тендеров запущен в фоновом режиме.');
    } catch (e) {
      alert(e instanceof Error ? e.message : 'Ошибка при запуске сбора');
    } finally {
      setActionLoading(null);
    }
  };

  const handleRunAll = async () => {
    if (templates.length === 0) return;
    setRunAllLoading(true);
    try {
      await mockApi.runAllPipelines();
      alert('Запущен процесс сканирования по всем активным шаблонам.');
    } catch (e) {
      alert('Ошибка при запуске общего сбора');
    } finally {
      setRunAllLoading(false);
    }
  };

  const handleDelete = async (e: React.MouseEvent, id: number) => {
    e.preventDefault();
    e.stopPropagation();

    if (window.confirm('Вы уверены, что хотите удалить этот шаблон из базы данных?')) {
      setActionLoading(id);
      try {
        await mockApi.deleteTemplate(id);
        setTemplates(prev => prev.filter(t => t.id !== id));
      } catch (err: any) {
        alert(`Ошибка удаления: ${err.message}`);
      } finally {
        setActionLoading(null);
      }
    }
  };

  const handleOpenEdit = (e: React.MouseEvent, template: Template) => {
    e.preventDefault();
    e.stopPropagation();
    setEditingTemplate(template);
    setFormData({ name: template.name, url: template.url });
    setIsModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await mockApi.saveTemplate({
        id: editingTemplate?.id,
        name: formData.name,
        url: formData.url,
        user_id: editingTemplate?.user_id || 1
      });
      setIsModalOpen(false);
      await loadData();
    } catch (err: any) {
      alert(`Ошибка при сохранении: ${err.message}`);
    }
  };

  if (loading) return (
    <div className="flex items-center justify-center h-96">
      <div className="flex flex-col items-center gap-4">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-indigo-600"></div>
        <p className="text-slate-400 font-medium animate-pulse">Синхронизация с сервером...</p>
      </div>
    </div>
  );

  if (error) return (
    <div className="p-8 flex flex-col items-center justify-center h-96 text-center">
      <div className="w-20 h-20 bg-rose-50 rounded-full flex items-center justify-center mb-6">
        <i className="fas fa-plug text-rose-500 text-3xl"></i>
      </div>
      <h3 className="text-2xl font-bold text-slate-800 mb-2">Ошибка подключения</h3>
      <p className="text-slate-500 max-w-md mb-8">{error}</p>
      <button onClick={() => loadData(true)} className="bg-slate-800 text-white px-8 py-3 rounded-2xl font-bold hover:bg-slate-700 transition flex items-center gap-2">
        <i className="fas fa-sync"></i> Повторить попытку
      </button>
    </div>
  );

  return (
    <div className="p-8">
      <div className="flex justify-between items-center mb-10">
        <div>
          <h2 className="text-3xl font-black text-slate-800 tracking-tight">Шаблоны поиска</h2>
          <p className="text-slate-500 mt-1">Настройте параметры мониторинга Контур.Закупки</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={handleRunAll}
            disabled={runAllLoading || templates.length === 0}
            className="bg-emerald-600 text-white px-8 py-3 rounded-2xl font-bold hover:bg-emerald-700 shadow-xl shadow-emerald-600/30 flex items-center gap-2 transition-all active:scale-95 disabled:opacity-50 disabled:grayscale disabled:scale-100"
          >
            <i className={`fas ${runAllLoading ? 'fa-spinner fa-spin' : 'fa-play-circle'}`}></i>
            Запустить всё
          </button>
          <button
            onClick={() => { setEditingTemplate(null); setFormData({name:'', url:''}); setIsModalOpen(true); }}
            className="bg-indigo-600 text-white px-8 py-3 rounded-2xl font-bold hover:bg-indigo-700 shadow-xl shadow-indigo-600/30 flex items-center gap-2 transition-transform active:scale-95"
          >
            <i className="fas fa-plus"></i> Создать новый
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4">
        {templates.map(temp => (
          <div key={temp.id} className={`bg-white border border-slate-200 rounded-3xl p-6 flex items-center justify-between shadow-sm transition-all hover:shadow-md ${actionLoading === temp.id ? 'opacity-50 pointer-events-none' : ''}`}>
            <div className="flex items-center gap-6">
              <div className="w-12 h-12 bg-slate-50 rounded-2xl flex items-center justify-center text-slate-400">
                <i className={`fas ${actionLoading === temp.id ? 'fa-spinner fa-spin text-indigo-500' : 'fa-database'}`}></i>
              </div>
              <div>
                <div className="flex items-center gap-2">
                   <h3 className="text-xl font-bold text-slate-800">{temp.name}</h3>
                   <span className="text-[10px] bg-indigo-50 text-indigo-600 px-2 py-0.5 rounded font-black">ID {temp.id}</span>
                </div>
                <div className="flex items-center gap-3 mt-1">
                   <p className="text-xs text-slate-400 font-mono truncate max-w-md">{temp.url}</p>
                   {temp.last_run_cost !== undefined && temp.last_run_cost > 0 && (
                     <div className="flex items-center gap-1.5 px-2 py-0.5 bg-amber-50 text-amber-700 rounded text-[10px] font-black uppercase tracking-wider">
                       <i className="fas fa-coins text-[8px]"></i>
                       Запуск: {temp.last_run_cost.toLocaleString('ru-RU')} ₽
                     </div>
                   )}
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => handleRun(temp.id)}
                className="px-4 py-2 bg-emerald-50 text-emerald-600 rounded-xl font-bold text-sm hover:bg-emerald-600 hover:text-white transition"
                title="Запустить сбор"
              >
                <i className="fas fa-play mr-2"></i> Пуск
              </button>
              <button
                onClick={(e) => handleOpenEdit(e, temp)}
                className="w-10 h-10 flex items-center justify-center bg-slate-50 text-slate-400 rounded-xl hover:bg-indigo-50 hover:text-indigo-600 transition"
                title="Редактировать"
              >
                <i className="fas fa-pen text-sm"></i>
              </button>
              <button
                onClick={(e) => handleDelete(e, temp.id)}
                className="w-10 h-10 flex items-center justify-center bg-slate-50 text-rose-400 rounded-xl hover:bg-rose-500 hover:text-white transition"
                title="Удалить из БД"
              >
                <i className="fas fa-trash-alt text-sm"></i>
              </button>
            </div>
          </div>
        ))}

        {templates.length === 0 && (
          <div className="py-24 text-center border-2 border-dashed border-slate-200 rounded-[40px] flex flex-col items-center">
            <div className="w-20 h-20 bg-slate-50 rounded-full flex items-center justify-center mb-4">
               <i className="fas fa-inbox text-slate-200 text-3xl"></i>
            </div>
            <p className="text-slate-400 font-bold text-lg">База данных пуста</p>
            <p className="text-slate-400 text-sm mt-1">Создайте первый шаблон, чтобы начать мониторинг тендеров.</p>
          </div>
        )}
      </div>

      {isModalOpen && (
        <div className="fixed inset-0 bg-slate-900/70 backdrop-blur-sm z-50 flex items-center justify-center p-6">
          <div className="bg-white w-full max-w-lg rounded-[32px] shadow-2xl animate-in zoom-in duration-300 overflow-hidden">
             <div className="p-8 border-b border-slate-50 flex justify-between items-center bg-slate-50/50">
                <h3 className="text-2xl font-black text-slate-800">
                  {editingTemplate ? 'Обновить настройки' : 'Инициализация монитора'}
                </h3>
                <button onClick={() => setIsModalOpen(false)} className="w-8 h-8 flex items-center justify-center rounded-full hover:bg-slate-200 transition text-slate-400"><i className="fas fa-times"></i></button>
             </div>
             <form onSubmit={handleSubmit} className="p-8 space-y-6">
                <div className="space-y-2">
                   <label className="text-[10px] font-black text-slate-400 uppercase tracking-widest block ml-1">Название шаблона</label>
                   <input
                      type="text" value={formData.name} onChange={e => setFormData({...formData, name: e.target.value})}
                      required placeholder="Например: Тендеры на ПО"
                      className="w-full bg-slate-50 border border-slate-200 px-6 py-4 rounded-2xl focus:ring-4 focus:ring-indigo-500/10 focus:border-indigo-500 focus:outline-none transition-all font-medium"
                   />
                </div>
                <div className="space-y-2">
                   <label className="text-[10px] font-black text-slate-400 uppercase tracking-widest block ml-1">Ссылка поиска Контур</label>
                   <input
                      type="url" value={formData.url} onChange={e => setFormData({...formData, url: e.target.value})}
                      required placeholder="https://zakupki.kontur.ru/..."
                      className="w-full bg-slate-50 border border-slate-200 px-6 py-4 rounded-2xl font-mono text-sm focus:ring-4 focus:ring-indigo-500/10 focus:border-indigo-500 focus:outline-none transition-all"
                   />
                </div>
                <div className="pt-4 flex gap-3">
                   <button type="button" onClick={() => setIsModalOpen(false)} className="flex-1 py-4 font-bold text-slate-500 hover:bg-slate-100 rounded-2xl transition">Отмена</button>
                   <button type="submit" className="flex-[2] bg-indigo-600 text-white py-4 font-bold rounded-2xl shadow-lg shadow-indigo-600/30 active:scale-95 hover:bg-indigo-700 transition">
                     {editingTemplate ? 'Сохранить изменения' : 'Создать шаблон'}
                   </button>
                </div>
             </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default TemplateManager;
