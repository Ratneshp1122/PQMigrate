import client from './client';
import { ScanRecord, ScanDetail, ScanEvent, Target } from '@/types';
export const getScans = async () => (await client.get<ScanRecord[]>('/scans')).data;
export const getScan = async (id: string | number) => (await client.get<ScanDetail>(`/scans/${id}`)).data;
export const getTargets = async () => (await client.get<Target[]>('/scans/targets')).data;
export const createScan = async (targetId: string) => (await client.post<ScanRecord>('/scans', { targetId })).data;
export const createRepositoryScan = async (githubUrl: string, ref: string) => (await client.post<ScanRecord>('/scans', { githubUrl, ref })).data;
export const deleteScan = async (id: string | number) => { await client.delete(`/scans/${id}`); };
export const cancelScan = async (id: string | number) => { await client.post(`/scans/${id}/cancel`); };
export async function downloadReport(id: string, format: string) {
  const { data } = await client.get(`/scans/${id}/report?format=${format}`, { responseType: 'blob' });
  const url = URL.createObjectURL(data); const link = document.createElement('a');
  link.href = url; link.download = `pqmigrate-scan-${id}.${format}.json`; link.click(); URL.revokeObjectURL(url);
}
// fetch streaming preserves the bearer header; tokens never enter an EventSource URL.
export async function streamEvents(id: string, after: number, signal: AbortSignal,
  receive: (event: ScanEvent) => void, finished: () => void) {
  const res = await fetch(`/api/scans/${id}/events?after=${after}`, {
    headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}`, Accept: 'text/event-stream' }, signal,
  });
  if (!res.ok || !res.body) throw new Error(`Progress stream unavailable (${res.status})`);
  const reader = res.body.getReader(); const decoder = new TextDecoder(); let pending = '';
  try {
    while (!signal.aborted) {
      const { value, done } = await reader.read(); if (done) break;
      pending += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n');
      let boundary: number;
      while ((boundary = pending.indexOf('\n\n')) >= 0) {
        const block = pending.slice(0, boundary); pending = pending.slice(boundary + 2);
        const kind = block.split('\n').find(l => l.startsWith('event:'))?.slice(6).trim();
        const payload = block.split('\n').filter(l => l.startsWith('data:')).map(l => l.slice(5).trimStart()).join('\n');
        if (kind === 'progress' && payload) receive(JSON.parse(payload));
        if (kind === 'finished') { finished(); return; }
      }
    }
  } finally { await reader.cancel().catch(() => {}); }
}
