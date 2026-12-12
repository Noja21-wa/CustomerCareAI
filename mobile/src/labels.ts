import { C } from './theme';

type Tone = { bg: string; fg: string };

const TONES: Record<string, Tone> = {
  expl: { bg: '#E1E4FF', fg: '#2330C9' },
  nonmon: { bg: '#C9F7EA', fg: '#057A5B' },
  mon: { bg: '#FFEDB8', fg: '#8A5600' },
  other: { bg: '#ECEAF6', fg: C.muted },
};

const REPONSES: Record<string, [string, string]> = {
  'Closed with explanation': ['Clos avec explication', 'expl'],
  'Closed with non-monetary relief': ['Clos, mesure corrective', 'nonmon'],
  'Closed with monetary relief': ['Clos, compensation', 'mon'],
  'In progress': ['En cours', 'other'],
  'Untimely response': ['Hors délai', 'other'],
  Closed: ['Clos', 'other'],
};

export function outcome(response: string): { label: string } & Tone {
  const [label, tone] = REPONSES[response] ?? [response, 'other'];
  return { label, ...TONES[tone] };
}

export const STATUT: Record<string, { label: string } & Tone> = {
  new: { label: 'Nouvelle', bg: '#FFE3EC', fg: '#B0124F' },
  analyzed: { label: 'Analysée', bg: '#E1E4FF', fg: '#2330C9' },
  replied: { label: 'Répondue', bg: '#C9F7EA', fg: '#057A5B' },
};

export const PALETTE = [C.blue, C.pink, C.yellow, C.mint, C.violet, '#FF8A3D'];