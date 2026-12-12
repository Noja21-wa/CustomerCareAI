import { useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { Count, Stats, api, errorMessage } from '@/api';
import { outcome, PALETTE } from '@/labels';
import { C, F } from '@/theme';
import { Band, Card, ErrorBox, Hint, Screen, Title } from '@/ui';

const fr = (n: number) => n.toLocaleString('fr-FR');

export default function QualityScreen() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setStats(await api<Stats>('/api/stats'));
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(useCallback(() => { load(); }, [load]));

  return (
    <Screen refreshing={loading} onRefresh={load}>
      <Band color={C.violet} light title="Tableau de bord qualité" who="Pour : le responsable qualité"
        text="Où en est le traitement, et quels problèmes reviennent le plus souvent dans l'historique." />
      {error ? <ErrorBox message={error} /> : null}
      {stats ? <Dashboard s={stats} /> : !error ? <Hint>Chargement…</Hint> : null}
    </Screen>
  );
}

function Dashboard({ s }: { s: Stats }) {
  const topProduct = s.products[0];
  const topIssue = s.issues[0];
  const monetary = s.responses.find((r) => r.label === 'Closed with monetary relief')?.count ?? 0;
  const shareProduct = Math.round((topProduct.count / s.total) * 100);
  const shareIssue = Math.round((topIssue.count / s.total) * 100);

  return (
    <>
      <Text style={styles.section}>Réclamations reçues dans l'application</Text>
      <View style={styles.tiles}>
        <Tile color={C.pink} fg="#fff" label="À traiter" value={s.live.new} />
        <Tile color={C.blue} fg="#fff" label="Analysées" value={s.live.analyzed} />
        <Tile color={C.mint} fg={C.ink} label="Répondues" value={s.live.replied} />
      </View>

      <Text style={styles.section}>Ce que montre l'historique ({fr(s.total)} réclamations)</Text>
      <Hint>
        {shareProduct} % concernent « {topProduct.label.split(' or ')[0]} » et {((monetary / s.total) * 100).toFixed(1).replace('.', ',')} % se sont terminées par une compensation.
      </Hint>

      <Card><Title>Produits</Title><Bars items={s.products} /></Card>
      <Card><Title>Problèmes les plus fréquents</Title><Bars items={s.issues} /></Card>
      <Card><Title>Issue des dossiers</Title><Bars items={s.responses} label={(l) => outcome(l).label} /></Card>
      <Card><Title>Réclamations par année</Title><Years items={s.years} /></Card>

      <View style={styles.insight}>
        <Text style={styles.insightTitle}>À traiter en priorité</Text>
        <Text style={styles.insightText}>
          Le problème « {topIssue.label} » pèse {shareIssue} % de l'historique : le corriger à la source réduirait le plus de réclamations.
        </Text>
      </View>
    </>
  );
}

function Tile({ color, fg, label, value }: { color: string; fg: string; label: string; value: number }) {
  return (
    <View style={[styles.tile, { backgroundColor: color }]}>
      <Text style={[styles.tileValue, { color: fg }]}>{value}</Text>
      <Text style={[styles.tileLabel, { color: fg }]}>{label}</Text>
    </View>
  );
}

function Bars({ items, label = (l: string) => l }: { items: Count[]; label?: (l: string) => string }) {
  const max = items[0]?.count || 1;
  return (
    <View style={styles.bars}>
      {items.map((it, i) => (
        <View key={it.label}>
          <View style={styles.barHead}>
            <Text style={styles.barLabel} numberOfLines={2}>{label(it.label)}</Text>
            <Text style={styles.barValue}>{fr(it.count)}</Text>
          </View>
          <View style={styles.track}>
            <View style={[styles.fill, { width: `${(it.count / max) * 100}%`, backgroundColor: PALETTE[i % PALETTE.length] }]} />
          </View>
        </View>
      ))}
    </View>
  );
}

function Years({ items }: { items: Count[] }) {
  const max = Math.max(...items.map((y) => y.count), 1);
  return (
    <View style={styles.years}>
      {items.map((y) => (
        <View key={y.label} style={styles.yearCol}>
          <View style={[styles.yearBar, { height: Math.max(4, (y.count / max) * 120) }]} />
          <Text style={styles.yearLabel}>{y.label.slice(2)}</Text>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  section: { fontFamily: F.displayBold, fontSize: 17, letterSpacing: -0.8, color: C.ink, marginTop: 14, paddingHorizontal: 4, lineHeight: 23 },
  tiles: { flexDirection: 'row', gap: 10 },
  tile: { flex: 1, borderRadius: 24, padding: 16, minHeight: 120, justifyContent: 'space-between' },
  tileValue: { fontFamily: F.displayBold, fontSize: 36, letterSpacing: -2 },
  tileLabel: { fontWeight: '700', fontSize: 13 },
  bars: { marginTop: 14, gap: 14 },
  barHead: { flexDirection: 'row', justifyContent: 'space-between', gap: 12, marginBottom: 6 },
  barLabel: { flex: 1, fontSize: 14, color: C.ink, lineHeight: 19 },
  barValue: { fontWeight: '800', fontSize: 14, color: C.ink },
  track: { height: 12, backgroundColor: C.bg, borderRadius: 6, overflow: 'hidden' },
  fill: { height: 12, borderRadius: 6 },
  years: { flexDirection: 'row', alignItems: 'flex-end', gap: 5, marginTop: 16, height: 150 },
  yearCol: { flex: 1, alignItems: 'center', justifyContent: 'flex-end' },
  yearBar: { width: '100%', backgroundColor: C.violet, borderTopLeftRadius: 8, borderTopRightRadius: 8 },
  yearLabel: { fontSize: 10, color: C.muted, fontWeight: '600', marginTop: 6 },
  insight: { backgroundColor: C.ink, borderRadius: 26, padding: 22, gap: 8, marginTop: 4 },
  insightTitle: { fontFamily: F.display, fontSize: 14, color: C.yellow, letterSpacing: -0.4 },
  insightText: { color: '#fff', fontSize: 15, lineHeight: 22 },
});