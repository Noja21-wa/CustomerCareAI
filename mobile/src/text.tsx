import React from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { C } from './theme';

// Affiche le texte du rapport : **gras**, pastilles « d'après le dossier X » et « hors dossiers ».
export function Rich({ text, size = 15 }: { text: string; size?: number }) {
  const parts: React.ReactNode[] = [];
  const re = /\*\*(.+?)\*\*|\(supported by cases?\s*([^)]*)\)|\(general suggestion[^)]*\)/gi;
  let last = 0;
  let key = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) parts.push(text.slice(last, m.index));
    if (m[1] !== undefined) {
      parts.push(<Text key={key++} style={s.bold}>{m[1]}</Text>);
    } else if (m[2] !== undefined) {
      parts.push(<Text key={key++} style={s.src}>{` d'après ${m[2].replace(/\band\b/gi, '+').trim()} `}</Text>);
    } else {
      parts.push(<Text key={key++} style={[s.src, s.gen]}>{' hors dossiers '}</Text>);
    }
    last = m.index + m[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return <Text style={[s.base, { fontSize: size, lineHeight: size * 1.45 }]}>{parts}</Text>;
}

// Affiche un bloc de lignes : les lignes commençant par * ou - deviennent des puces.
export function RichBlock({ text }: { text: string }) {
  const lines = (text || '').split('\n').filter((l) => l.trim());
  return (
    <View style={s.block}>
      {lines.map((line, i) => {
        const bullet = line.match(/^\s*[*\-•]\s+(.*)/);
        return bullet ? (
          <View key={i} style={s.row}>
            <View style={s.dot} />
            <View style={s.flex}><Rich text={bullet[1]} /></View>
          </View>
        ) : (
          <Rich key={i} text={line} />
        );
      })}
    </View>
  );
}

const s = StyleSheet.create({
  base: { color: C.ink },
  bold: { fontWeight: '700' },
  src: { backgroundColor: '#E1E4FF', color: '#2330C9', fontSize: 12, fontWeight: '700' },
  gen: { backgroundColor: '#FFD9E8', color: '#B0124F' },
  block: { gap: 10 },
  row: { flexDirection: 'row', gap: 10, alignItems: 'flex-start' },
  dot: { width: 7, height: 7, borderRadius: 4, backgroundColor: C.pink, marginTop: 8 },
  flex: { flex: 1 },
});