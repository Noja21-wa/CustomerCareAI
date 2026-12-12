// Même palette que la version web de CustomerCare AI.
export const C = {
  ink: '#14112E',
  blue: '#3A47FF',
  pink: '#FF3D8B',
  yellow: '#FFC933',
  mint: '#12D6A0',
  violet: '#7A3CFF',
  bg: '#F5F2FF',
  white: '#FFFFFF',
  muted: '#6B6890',
  line: '#E4DFF7',
  errBg: '#FFE3EC',
  errText: '#8B1239',
} as const;

export const R = { card: 28, band: 32, pill: 999, field: 18 } as const;

// Polices : Unbounded pour les titres et les chiffres (chargée dans _layout.tsx), police système pour le texte.
export const F = {
  display: 'Unbounded_600SemiBold',
  displayBold: 'Unbounded_800ExtraBold',
} as const;