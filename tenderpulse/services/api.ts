
import { Template, Tender, User } from '../types';

const BASE_URL = 'http://127.0.0.1:8000';

const getToken = () => localStorage.getItem('tp_token');
const setToken = (token: string) => localStorage.setItem('tp_token', token);
export const removeToken = () => localStorage.removeItem('tp_token');

const getPersistedHistory = (): any[] => {
  const data = localStorage.getItem('tp_run_history');
  return data ? JSON.parse(data) : [];
};

const savePersistedHistory = (history: any[]) => {
  localStorage.setItem('tp_run_history', JSON.stringify(history));
};

const handleFetch = async (url: string, options: RequestInit = {}) => {
  const token = getToken();

  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  try {
    const response = await fetch(url, { ...options, headers });

    if (response.status === 401 && !url.includes('/login')) {
      removeToken();
      window.location.reload();
      throw new Error('Сессия истекла. Пожалуйста, войдите снова.');
    }

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Unknown API Error' }));
      let message = errorData.detail || `HTTP Error ${response.status}`;
      if (message === 'Invalid credentials' || message === 'Invalid token') {
        message = 'Неверный логин или пароль';
      }
      throw new Error(message);
    }
    return response.json();
  } catch (err: any) {
    if (err instanceof TypeError && err.message === 'Failed to fetch') {
      throw new Error('Сервер недоступен.');
    }
    throw err;
  }
};

export const mockApi = {
  login: async (email: string, password: string): Promise<void> => {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);

    const data = await handleFetch(`${BASE_URL}/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData,
    });
    setToken(data.access_token);
  },

  updateProfile: async (data: {
    current_password: string;
    new_email?: string;
    new_password?: string;
    kontur_login?: string;
    kontur_password?: string;
  }): Promise<{ message: string }> => {
    return handleFetch(`${BASE_URL}/me/update`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },

  register: async (email: string, password: string): Promise<void> => {
    const data = await handleFetch(`${BASE_URL}/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    });
    setToken(data.access_token);
  },

  logout: () => {
    removeToken();
    window.location.reload();
  },

  isAuthenticated: () => !!getToken(),

  getTemplates: async (): Promise<Template[]> => {
    return handleFetch(`${BASE_URL}/templates`);
  },

  saveTemplate: async (template: Partial<Template>): Promise<Template> => {
    const isUpdate = !!template.id;
    const method = isUpdate ? 'PUT' : 'POST';
    const url = isUpdate ? `${BASE_URL}/templates/${template.id}` : `${BASE_URL}/templates`;

    return handleFetch(url, {
      method: method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: template.name,
        url: template.url,
        user_id: template.user_id || 1
      }),
    });
  },

  deleteTemplate: async (id: number): Promise<void> => {
    return handleFetch(`${BASE_URL}/templates/${id}`, {
      method: 'DELETE',
    });
  },

  getTenders: async (templateId: number): Promise<Tender[]> => {
    const tenders = await handleFetch(`${BASE_URL}/templates/${templateId}/tenders`);
    const tendersWithAnalysis = await Promise.all(tenders.map(async (t: any) => {
      try {
        const analysis = await handleFetch(`${BASE_URL}/tenders/${t.id}/analysis`);
        return {
          ...t,
          is_match: Number(analysis.verdict) === 1,
          doc_site: Number(t.doc_site) === 1,
          relevance_score: analysis.relevance,
          reason: analysis.reason,
          summary: analysis.summary
        };
      } catch (e) {
        return { ...t, is_match: false, doc_site: false };
      }
    }));
    return tendersWithAnalysis;
  },

  markAsFavorite: async (tenderId: number): Promise<{ message: string }> => {
    return handleFetch(`${BASE_URL}/tenders/${tenderId}/favorite`, {
      method: 'POST',
    });
  },

  updateTenderStatus: async (tenderId: number, status: string): Promise<void> => {
    return handleFetch(`${BASE_URL}/tenders/${tenderId}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    });
  },

  getStats: async () => {
    try {
      const [templates, history] = await Promise.all([
        mockApi.getTemplates(),
        handleFetch(`${BASE_URL}/history`)
      ]);

      const templateStats = [];
      let totalTenders = 0;
      let relevantCount = 0;
      let summaryCount = 0;

      for (const temp of templates) {
        let allTenders: any[] = [];
        try {
          // Получаем все тендеры шаблона
          allTenders = await handleFetch(`${BASE_URL}/templates/${temp.id}/tenders`);
        } catch (e) {
          allTenders = [];
        }

        const runStartTime =temp.start_at ? Date.parse(temp.start_at) : 0;

        const currentRunTenders = allTenders.filter(t => {
          if (!t.extract_at || temp.status === 'error') return false;
          const tenderDate = Date.parse(t.extract_at);
          return tenderDate >= runStartTime;
        });

        const processedTenders = currentRunTenders.filter(t => t.status === 'finished');

        const analyses = await Promise.allSettled(
          currentRunTenders.map((t: any) => handleFetch(`${BASE_URL}/tenders/${t.id}/analysis`))
        );

        let tempRelevant = 0;
        let tempAiSummaries = 0;

        currentRunTenders.forEach((t, idx) => {
          const res = analyses[idx];
          if (res.status === 'fulfilled' && res.value) {
            if (Number(res.value.verdict) === 1) tempRelevant++;
            if (res.value.summary) tempAiSummaries++;
          }
        });

        templateStats.push({
          ...temp,
          found: currentRunTenders.length,
          processed: processedTenders.length,
          relevant: tempRelevant,
          total_run_cost: temp.run_cost || 0
        });

        totalTenders += currentRunTenders.length;
        relevantCount += tempRelevant;
        summaryCount += tempAiSummaries;
      }

      return {
        summary: {
          active_templates: templates.length,
          total_tenders: totalTenders,
          relevant_matches: relevantCount,
          ai_summaries: summaryCount
        },
        templates: templateStats,
        run_history: history
      };
    } catch (e) {
      console.error("Ошибка получения статистики:", e);
      return {
        summary: { active_templates: 0, total_tenders: 0, relevant_matches: 0, ai_summaries: 0 },
        templates: [],
        run_history: []
      };
    }
  },

  runPipeline: async (templateId: number): Promise<void> => {
    return handleFetch(`${BASE_URL}/templates/${templateId}/run`, {
      method: 'POST',
    });
  },

  runAllPipelines: async (): Promise<void> => {
    return handleFetch(`${BASE_URL}/templates/run-all`, {
      method: 'POST',
    });
  }
};
