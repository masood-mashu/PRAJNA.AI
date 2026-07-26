import axios from 'axios';

const API_BASE = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// ─── NL Query ───
export const askQuery = async (query: string, lang = 'en') => {
  const { data } = await api.post('/v1/ask', { query, lang });
  return data;
};

// ─── Cases ───
export const getCases = async (params: Record<string, any> = {}) => {
  const { data } = await api.get('/v1/cases', { params });
  return data;
};

export const getCaseDetail = async (caseId: number) => {
  const { data } = await api.get(`/v1/cases/${caseId}`);
  return data;
};

// ─── Graph ───
export const getEntityLinks = async (entityId: string, hops = 2) => {
  const { data } = await api.get(`/v1/entity/${entityId}/links`, { params: { hops } });
  return data;
};

export const getGraphPath = async (source: string, target: string) => {
  const { data } = await api.post('/v1/graph/path', null, { params: { source, target } });
  return data;
};

export const getGraphNetworks = async (minMembers = 2) => {
  const { data } = await api.get('/v1/graph/networks', { params: { min_members: minMembers } });
  return data;
};

export const getGraphStats = async () => {
  const { data } = await api.get('/v1/graph/stats');
  return data;
};

export const getGraphCentrality = async (topN = 20) => {
  const { data } = await api.post('/v1/graph/centrality', null, { params: { top_n: topN } });
  return data;
};

export const searchEntity = async (name: string) => {
  const { data } = await api.get(`/v1/entity/search/${encodeURIComponent(name)}`);
  return data;
};

// ─── Geo ───
export const getHotspots = async (params: Record<string, any> = {}) => {
  const { data } = await api.get('/v1/geo/hotspots', { params });
  return data;
};

export const getHeatmapPoints = async (district?: string) => {
  const { data } = await api.get('/v1/geo/heatmap', { params: { district } });
  return data;
};

export const getDistrictSummary = async () => {
  const { data } = await api.get('/v1/geo/districts');
  return data;
};

// ─── Stats ───
export const getOverviewStats = async () => {
  const { data } = await api.get('/v1/stats/overview');
  return data;
};

export default api;
