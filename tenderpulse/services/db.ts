
import { Template, PipelineStatus } from '../types';

export const db = {
  // SELECT * FROM templates
  queryTemplates: (): Template[] => {
    return _rawGet();
  },

  // INSERT INTO / UPDATE templates
  upsertTemplate: (payload: Partial<Template>): Template => {
    const templates = _rawGet();
    let result: Template;

    if (payload.id) {
      // UPDATE
      const index = templates.findIndex(t => t.id === Number(payload.id));
      if (index !== -1) {
        templates[index] = { ...templates[index], ...payload } as Template;
        result = templates[index];
      } else {
        throw new Error("Template not found");
      }
    } else {
      // INSERT
      const nextId = templates.length > 0 ? Math.max(...templates.map(t => t.id)) + 1 : 1;
      const newTemplate: Template = {
        id: nextId,
        name: payload.name || 'Untitled',
        url: payload.url || '',
        // Fix: Added missing required user_id and removed success which is not in Template interface
        user_id: 1,
        create_date: new Date().toISOString(),
        last_scan_date: null,
        status: PipelineStatus.CREATED,
        success: null,
        last_run_cost: 0,
        total_run_cost: 0
      };
      templates.push(newTemplate);
      result = newTemplate;
    }

    localStorage.setItem(STORAGE_KEY, JSON.stringify(templates));
    return result;
  },

  // DELETE FROM templates WHERE id = ?
  deleteTemplate: (id: number): void => {
    const templates = _rawGet();
    const filtered = templates.filter(t => t.id !== Number(id));
    localStorage.setItem(STORAGE_KEY, JSON.stringify(filtered));
  }
};
