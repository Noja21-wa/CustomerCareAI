import { API_URL } from './config';

export class ApiError extends Error {}

type Options = { method?: 'GET' | 'POST'; body?: unknown; timeoutMs?: number };

export async function api<T>(path: string, options: Options = {}): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), options.timeoutMs ?? 15000);
  try {
    const res = await fetch(API_URL + path, {
      method: options.method ?? 'GET',
      headers: options.body ? { 'Content-Type': 'application/json' } : undefined,
      body: options.body ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    });
    let data: { detail?: unknown } | null = null;
    try {
      data = await res.json();
    } catch {
      data = null;
    }
    if (!res.ok) {
      throw new ApiError(typeof data?.detail === 'string' ? data.detail : `Erreur du serveur (${res.status}).`);
    }
    return data as T;
  } catch (e) {
    if (e instanceof ApiError) throw e;
    throw new ApiError(
      `Impossible de joindre le serveur (${API_URL}). Vérifie qu'il est lancé avec --host 0.0.0.0 et que le téléphone est sur le même Wi-Fi que le PC.`
    );
  } finally {
    clearTimeout(timer);
  }
}

export type TrackResult = {
  ref: string;
  created: string;
  text: string;
  status: 'processing' | 'replied';
  reply: string | null;
  replied: string | null;
};

export function when(iso: string | null | undefined): string {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleString('fr-FR', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
  } catch {
    return iso;
  }
}

export function errorMessage(e: unknown): string {
  return e instanceof ApiError ? e.message : 'Erreur inattendue.';
}

export type Status = 'new' | 'analyzed' | 'replied';

export type TicketItem = {
  id: number; ref: string; name: string; text: string; status: Status; created: string; replied: string | null;
};

export type CaseItem = {
  id: string; product: string; issue: string; company: string; response: string; date: string; similarity: number; text: string;
};

export type Analysis = {
  summary: string; steps: string; draft: string; raw: string;
  confidence?: 'good' | 'weak' | 'none'; cases: CaseItem[];
};

export type TicketDetail = TicketItem & { analysis: Analysis | null; reply: string | null };

export type Count = { label: string; count: number };

export type Stats = {
  total: number; companies: number; products: Count[]; issues: Count[]; responses: Count[]; years: Count[];
  live: { new: number; analyzed: number; replied: number };
};