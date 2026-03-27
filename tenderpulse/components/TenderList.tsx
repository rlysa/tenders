
import React, { useState, useEffect } from 'react';
import { mockApi } from '../services/api';
import { Tender, Template } from '../types';

type DateFilterType = 'all' | 'today' | '3days' | 'week';

const TenderList: React.FC = () => {
  const [templates, setTemplates] = useState<Template[]>([]);
  const [selectedTemplate, setSelectedTemplate] = useState<number | null>(null);
  const [tenders, setTenders] = useState<Tender[]>([]);
  const [loading, setLoading] = useState(false);
  const [favLoading, setFavLoading] = useState(false);
  const [statusLoading, setStatusLoading] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<'all' | 'match' | 'nomatch'>('all');
  const [dateFilter, setDateFilter] = useState<DateFilterType>('all');
  const [platformFilter, setPlatformFilter] = useState<'all' | 'internal' | 'external'>('all');

  // State for the detail modal
  const [detailTender, setDetailTender] = useState<Tender | null>(null);

  const loadInitialData = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await mockApi.getTemplates();
      setTemplates(data);
      if (data.length > 0) {
        setSelectedTemplate(data[0].id);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadInitialData();
  }, []);

  useEffect(() => {
    const fetchTenders = async () => {
      if (!selectedTemplate) return;
      setLoading(true);
      setError(null);
      try {
        const data = await mockApi.getTenders(selectedTemplate);
        setTenders(data);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    fetchTenders();
  }, [selectedTemplate]);

  const filteredTenders = tenders.filter(t => {
    const matchesRelevance =
      filter === 'all' ? true :
      filter === 'match' ? t.is_match :
      !t.is_match;

    if (!matchesRelevance) return false;

    const matchesPlatform =
      platformFilter === 'all' ? true :
      platformFilter === 'internal' ? t.doc_site :
      !t.doc_site;

    if (!matchesPlatform) return false;

    if (dateFilter === 'all') return true;
    if (!t.extract_at) return false;

    const extractDate = new Date(t.extract_at);
    const now = new Date();
    const diffTime = now.getTime() - extractDate.getTime();
    const diffDays = diffTime / (1000 * 3600 * 24);

    if (dateFilter === 'today') {
      return extractDate.toDateString() === now.toDateString();
    }
    if (dateFilter === '3days') {
      return diffDays <= 3;
    }
    if (dateFilter === 'week') {
      return diffDays <= 7;
    }

    return true;
  });

  const formatDate = (dateStr?: string) => {
    if (!dateStr) return 'Н/Д';
    const date = new Date(dateStr);
    return date.toLocaleString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const handleMarkAsFavorite = async (tenderId: number) => {
    setFavLoading(true);
    try {
      const res = await mockApi.markAsFavorite(tenderId);
      // Mark as viewed as requested
      await mockApi.updateTenderStatus(tenderId, 'favorite');
      setTenders(prev => prev.map(t => t.id === tenderId ? { ...t, status: 'favorite' } : t));
      alert(res.message);
    } catch (err: any) {
      alert(`Ошибка: ${err.message}`);
    } finally {
      setFavLoading(false);
    }
  };

  const handleUpdateStatus = async (tenderId: number, status: string) => {
    setStatusLoading(tenderId);
    try {
      await mockApi.updateTenderStatus(tenderId, status);
      setTenders(prev => prev.map(t => t.id === tenderId ? { ...t, status } : t));
      if (detailTender && detailTender.id === tenderId) {
        setDetailTender({ ...detailTender, status });
      }
    } catch (err: any) {
      alert(`Ошибка при обновлении статуса: ${err.message}`);
    } finally {
      setStatusLoading(null);
    }
  };

  if (error) {
    return (
      <div className="p-8 flex flex-col items-center justify-center h-[70vh] text-center">
        <div className="w-16 h-16 bg-rose-50 rounded-2xl flex items-center justify-center text-rose-500 mb-6">
          <i className="fas fa-wifi-slash text-2xl"></i>
        </div>
        <h3 className="text-xl font-bold text-slate-800 mb-2">Ошибка подключения</h3>
        <p className="text-slate-500 max-w-sm mb-8">{error}</p>
        <button
          onClick={loadInitialData}
          className="bg-indigo-600 text-white px-6 py-2 rounded-xl font-bold hover:bg-indigo-700 transition"
        >
          Повторить попытку
        </button>
      </div>
    );
  }

  return (
    <div className="p-8">
      <div className="flex flex-col xl:flex-row justify-between items-start xl:items-end mb-10 gap-6">
        <div className="flex-1">
          <h2 className="text-3xl font-black text-slate-800 tracking-tight">Анализ тендеров</h2>
          <div className="flex flex-wrap items-center gap-4 mt-2">
            <select
              value={selectedTemplate || ''}
              onChange={(e) => setSelectedTemplate(Number(e.target.value))}
              disabled={loading || templates.length === 0}
              className="bg-white border border-slate-200 px-4 py-2 rounded-xl text-sm font-bold text-indigo-600 focus:outline-none focus:ring-4 focus:ring-indigo-500/10 shadow-sm disabled:opacity-50"
            >
              {templates.length === 0 ? (
                <option value="">Шаблоны не найдены</option>
              ) : (
                templates.map(t => <option key={t.id} value={t.id}>{t.name}</option>)
              )}
            </select>
            <div className="h-6 w-px bg-slate-200 hidden md:block"></div>
            <p className="text-slate-400 text-sm">Найдено записей: {filteredTenders.length}</p>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row gap-4 w-full xl:w-auto">
          <div className="bg-slate-100 p-1.5 rounded-2xl flex gap-1 shadow-inner">
            {(['all', 'today', '3days', 'week'] as const).map(f => (
              <button
                key={f}
                onClick={() => setDateFilter(f)}
                className={`flex-1 sm:flex-none px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${
                  dateFilter === f ? 'bg-white text-indigo-600 shadow-md' : 'text-slate-400 hover:text-slate-600'
                }`}
              >
                {f === 'today' ? 'Сегодня' : f === '3days' ? '3 дня' : f === 'week' ? 'Неделя' : 'Все время'}
              </button>
            ))}
          </div>

          <div className="bg-slate-100 p-1.5 rounded-2xl flex gap-1 shadow-inner">
            {(['all', 'internal', 'external'] as const).map(f => (
              <button
                key={f}
                onClick={() => setPlatformFilter(f)}
                className={`flex-1 sm:flex-none px-4 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${
                  platformFilter === f ? 'bg-white text-indigo-600 shadow-md' : 'text-slate-400 hover:text-slate-600'
                }`}
              >
                {f === 'internal' ? 'Внутренняя' : f === 'external' ? 'Внешняя' : 'Все площадки'}
              </button>
            ))}
          </div>

          <div className="bg-slate-100 p-1.5 rounded-2xl flex gap-1 shadow-inner">
            {(['all', 'match', 'nomatch'] as const).map(f => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`flex-1 sm:flex-none px-5 py-2 rounded-xl text-[10px] font-black uppercase tracking-widest transition-all ${
                  filter === f ? 'bg-white text-indigo-600 shadow-md' : 'text-slate-400 hover:text-slate-600'
                }`}
              >
                {f === 'match' ? 'Релевантные' : f === 'nomatch' ? 'Нерелевантные' : 'Все'}
              </button>
            ))}
          </div>
        </div>
      </div>

      {loading ? (
        <div className="py-20 text-center">
           <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-indigo-600 mx-auto mb-4"></div>
           <p className="text-slate-400 animate-pulse font-medium">Получение данных...</p>
        </div>
      ) : (
        <div className="space-y-6">
          {filteredTenders.map(tender => (
            <div
              key={tender.id}
              onClick={() => setDetailTender(tender)}
              className="bg-white rounded-[32px] border border-slate-200 overflow-hidden shadow-sm hover:shadow-xl hover:border-indigo-300 transition-all group cursor-pointer"
            >
              <div className="p-8">
                <div className="flex justify-between items-start mb-6">
                  <div className="flex-1">
                    <div className="flex flex-wrap items-center gap-3 mb-3">
                      <span className={`text-[10px] font-black uppercase tracking-widest px-3 py-1 rounded-full ${
                        tender.is_match ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'
                      }`}>
                        {tender.is_match ? 'Релевантный' : 'Нерелевантный'}
                      </span>
                      <span className="text-slate-200 hidden sm:inline">/</span>
                      <span className={`text-[10px] font-black uppercase tracking-widest px-3 py-1 rounded-full ${
                        tender.doc_site  ? 'bg-amber-100 text-amber-700' : 'bg-blue-100 text-blue-700'
                      }`}>
                        {tender.doc_site ? 'Внутренныяя площадка' : 'ВнешняAя площадка'}
                      </span>
                      <span className="text-slate-200 hidden sm:inline">/</span>
                      <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest flex items-center gap-1">
                        <i className="far fa-clock"></i> {formatDate(tender.extract_at)}
                      </span>
                      <span className="text-slate-200 hidden sm:inline">/</span>
                      <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest">ID {tender.id}</span>
                      {tender.status === 'favorite' && (
                        <span className="text-[10px] font-black bg-slate-100 text-slate-500 uppercase tracking-widest px-2 py-0.5 rounded flex items-center gap-1">
                          <i className="fas fa-eye text-[8px]"></i> В избранном
                        </span>
                      )}
                      {tender.status === 'correct' && (
                        <span className="text-[10px] font-black bg-emerald-50 text-emerald-600 uppercase tracking-widest px-2 py-0.5 rounded flex items-center gap-1">
                          <i className="fas fa-check text-[8px]"></i> Верно
                        </span>
                      )}
                      {tender.status === 'incorrect' && (
                        <span className="text-[10px] font-black bg-rose-50 text-rose-600 uppercase tracking-widest px-2 py-0.5 rounded flex items-center gap-1">
                          <i className="fas fa-times text-[8px]"></i> Неверно
                        </span>
                      )}
                    </div>
                    <h3 className="text-2xl font-black text-slate-800 leading-tight group-hover:text-indigo-600 transition-colors">{tender.name}</h3>
                    <p className="text-slate-500 font-bold mt-2 flex items-center gap-2">
                      <i className="fas fa-building text-slate-300"></i> {tender.customer}
                    </p>
                  </div>
                  <div className="text-right hidden sm:block">
                    <p className="text-3xl font-black text-slate-800 tracking-tighter">
                      {tender.cost ? tender.cost : 'Н/Д'}
                    </p>
                    <div className="mt-3 flex flex-col items-end">
                      <div className="w-40 flex justify-between items-center mb-1.5">
                        <span className="text-[9px] font-black text-slate-400 uppercase tracking-widest">релевантность</span>
                        <span className="text-[9px] font-black text-indigo-600 uppercase">{tender.relevance_score || 0}%</span>
                      </div>
                      <div className="w-40 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div className="h-full bg-indigo-500 rounded-full" style={{width: `${tender.relevance_score || 0}%`}}></div>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 p-6 bg-slate-50 rounded-3xl border border-slate-100">
                  <div>
                    <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-[2px] mb-3">Ответ AI</h4>
                    <p className="text-slate-700 text-sm leading-relaxed line-clamp-2">{tender.reason || 'Детальный анализ еще не проведен.'}</p>
                  </div>
                  <div>
                     <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-[2px] mb-3">Краткое описание</h4>
                     <p className="text-slate-700 text-sm leading-relaxed line-clamp-2">{tender.summary || 'Ожидание парсинга документов...'}</p>
                  </div>
                </div>
              </div>
              <div className="px-8 py-4 bg-slate-50/50 border-t border-slate-100 flex justify-between items-center">
                 <span className="text-xs text-slate-400 font-medium tracking-tight">Нажмите для просмотра деталей</span>
                 <div className="text-sm font-black text-indigo-600 flex items-center gap-2 group-hover:translate-x-1 transition-transform">
                   Подробнее <i className="fas fa-arrow-right text-[10px]"></i>
                 </div>
              </div>
            </div>
          ))}

          {filteredTenders.length === 0 && !loading && (
            <div className="py-32 text-center bg-white border-2 border-dashed border-slate-200 rounded-[40px]">
              <i className="fas fa-ghost text-slate-200 text-5xl mb-4"></i>
              <h3 className="text-xl font-bold text-slate-400">Тендеры не найдены.</h3>
              <p className="text-slate-400 text-sm mt-1">Попробуйте изменить фильтры релевантности или времени.</p>
            </div>
          )}
        </div>
      )}

      {/* Detail Modal */}
      {detailTender && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 sm:p-6 md:p-10">
          <div className="absolute inset-0 bg-slate-900/80 backdrop-blur-md" onClick={() => setDetailTender(null)}></div>
          <div className="bg-white w-full max-w-4xl max-h-[90vh] rounded-[40px] shadow-2xl relative z-10 overflow-hidden flex flex-col animate-in zoom-in duration-300">
            <div className="p-8 border-b border-slate-100 flex justify-between items-start sticky top-0 bg-white z-20">
              <div className="flex-1 pr-8">
                 <div className="flex items-center gap-3 mb-2">
                    <span className={`text-[10px] font-black uppercase tracking-[2px] px-3 py-1 rounded-full ${
                      detailTender.is_match ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'
                    }`}>
                      {detailTender.is_match ? 'Релевантный' : 'Нерелевантный'}
                    </span>
                    <span className={`text-[10px] font-black uppercase tracking-[2px] px-3 py-1 rounded-full ${
                      detailTender.doc_site ? 'bg-amber-100 text-amber-700' : 'bg-blue-100 text-blue-700'
                    }`}>
                      {detailTender.doc_site ? 'Внутренняя площадка' : 'Внешняя площадка'}
                    </span>
                    <span className="text-[10px] font-black text-slate-400 uppercase tracking-[2px]">{formatDate(detailTender.extract_at)}</span>
                 </div>
                 <h3 className="text-2xl font-black text-slate-800 leading-tight">{detailTender.name}</h3>
                 <p className="text-slate-500 font-bold mt-2">{detailTender.customer}</p>
              </div>
              <button onClick={() => setDetailTender(null)} className="w-12 h-12 flex items-center justify-center rounded-full bg-slate-50 text-slate-400 hover:bg-slate-100 hover:text-slate-600 transition shrink-0">
                <i className="fas fa-times fa-lg"></i>
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-8 space-y-10 custom-scrollbar">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="bg-slate-50 p-6 rounded-[28px] border border-slate-100">
                  <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-[2px] mb-2">Стоимость</h4>
                  <p className="text-2xl font-black text-slate-900 tracking-tighter">{detailTender.cost || 'Не указано'}</p>
                </div>
                <div className="bg-slate-50 p-6 rounded-[28px] border border-slate-100">
                  <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-[2px] mb-2">Релевантность</h4>
                  <p className="text-2xl font-black text-indigo-600 tracking-tighter">{detailTender.relevance_score || 0}%</p>
                </div>
              </div>

              <div className="space-y-4">
                 <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-[3px] flex items-center gap-2">
                   <i className="fas fa-brain text-indigo-500"></i> Обоснование ответа AI
                 </h4>
                 <div className="bg-indigo-50/30 p-8 rounded-[32px] border border-indigo-100/50">
                   <p className="text-slate-700 leading-relaxed text-lg font-medium">
                     {detailTender.reason || 'Данные обоснования отсутствуют.'}
                   </p>
                 </div>
              </div>

              <div className="space-y-4">
                 <h4 className="text-[10px] font-black text-slate-400 uppercase tracking-[3px] flex items-center gap-2">
                   <i className="fas fa-align-left text-indigo-500"></i> Краткое содержание документов
                 </h4>
                 <div className="bg-slate-50 p-8 rounded-[32px] border border-slate-100">
                   <p className="text-slate-700 leading-relaxed whitespace-pre-wrap">
                     {detailTender.summary || 'Краткое содержание генерируется фоновой службой. Пожалуйста, проверьте позже.'}
                   </p>
                 </div>
              </div>
            </div>

            <div className="p-8 border-t border-slate-100 bg-slate-50/30 flex flex-col sm:flex-row gap-4 items-center justify-between">
              <div className="text-slate-400 text-xs font-medium">

              </div>
              <div className="flex flex-wrap gap-4 w-full sm:w-auto justify-end">
                <button
                  onClick={() => setDetailTender(null)}
                  className="px-6 py-3 rounded-2xl font-bold text-slate-500 hover:bg-slate-200 transition"
                >
                  Закрыть
                </button>

                <div className="flex gap-2">
                  <button
                    onClick={() => handleUpdateStatus(detailTender.id, 'correct')}
                    disabled={statusLoading === detailTender.id}
                    className={`px-6 py-3 rounded-2xl font-bold transition flex items-center gap-2 ${
                      detailTender.status === 'correct'
                        ? 'bg-emerald-600 text-white shadow-lg shadow-emerald-600/20'
                        : 'bg-emerald-50 text-emerald-600 hover:bg-emerald-100'
                    }`}
                  >
                    {statusLoading === detailTender.id ? <i className="fas fa-spinner fa-spin"></i> : <i className="fas fa-check-circle"></i>}
                    Ответ AI корректен
                  </button>
                  <button
                    onClick={() => handleUpdateStatus(detailTender.id, 'incorrect')}
                    disabled={statusLoading === detailTender.id}
                    className={`px-6 py-3 rounded-2xl font-bold transition flex items-center gap-2 ${
                      detailTender.status === 'incorrect'
                        ? 'bg-rose-600 text-white shadow-lg shadow-rose-600/20'
                        : 'bg-rose-50 text-rose-600 hover:bg-rose-100'
                    }`}
                  >
                    {statusLoading === detailTender.id ? <i className="fas fa-spinner fa-spin"></i> : <i className="fas fa-times-circle"></i>}
                    Ответ AI некорректен
                  </button>
                </div>

                <button
                  onClick={() => handleMarkAsFavorite(detailTender.id)}
                  disabled={favLoading}
                  className="px-6 py-3 bg-indigo-50 text-indigo-600 border border-indigo-100 rounded-2xl font-bold hover:bg-indigo-100 transition active:scale-95 disabled:opacity-50 flex items-center gap-2"
                >
                  {favLoading ? <i className="fas fa-spinner fa-spin"></i> : <i className="fas fa-heart"></i>}
                  В избранное (Контур)
                </button>
                <a
                  href={detailTender.url}
                  target="_blank"
                  rel="noreferrer"
                  className="px-6 py-3 bg-indigo-600 text-white rounded-2xl font-bold hover:bg-indigo-700 shadow-xl shadow-indigo-600/20 text-center transition active:scale-95 flex items-center gap-2"
                >
                  Источник <i className="fas fa-external-link-alt text-[10px]"></i>
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default TenderList;
