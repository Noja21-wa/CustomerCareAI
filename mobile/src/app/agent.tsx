import { useFocusEffect } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { Analysis, CaseItem, TicketDetail, TicketItem, api, errorMessage, when } from '@/api';
import { outcome, STATUT } from '@/labels';
import { C, F, R } from '@/theme';
import { RichBlock } from '@/text';
import { BackLink, Badge, Band, Btn, Card, ErrorBox, Field, Gauge, Hint, Notice, Screen, Stages, Title } from '@/ui';

const BAND = {
  color: C.blue, light: true, title: "Bureau de l'agent", who: 'Pour : le conseiller clientèle',
  text: "Ouvre une réclamation, laisse l'assistant retrouver les cas similaires, corrige le brouillon puis envoie la réponse.",
};

export default function AgentScreen() {
  const [list, setList] = useState<TicketItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [openId, setOpenId] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setList(await api<TicketItem[]>('/api/agent/tickets'));
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  }, []);

  // la liste se recharge à chaque fois qu'on revient sur l'onglet
  useFocusEffect(useCallback(() => { load(); }, [load]));

  if (openId !== null) {
    return <Detail id={openId} onBack={() => { setOpenId(null); load(); }} />;
  }

  const waiting = list.filter((t) => t.status !== 'replied').length;

  return (
    <Screen refreshing={loading} onRefresh={load}>
      <Band {...BAND} />
      <Card>
        <Title>Boîte de réception</Title>
        <Hint>{list.length ? `${waiting} en attente sur ${list.length}. Tire vers le bas pour actualiser.` : 'Tire vers le bas pour actualiser.'}</Hint>
        {error ? <ErrorBox message={error} /> : null}
        {!error && !list.length && !loading ? <Hint>Aucune réclamation reçue pour le moment. Dépose-en une depuis l'onglet Client.</Hint> : null}
      </Card>
      {list.map((t) => <TicketRow key={t.id} t={t} onPress={() => setOpenId(t.id)} />)}
    </Screen>
  );
}

function TicketRow({ t, onPress }: { t: TicketItem; onPress: () => void }) {
  const st = STATUT[t.status];
  return (
    <Pressable onPress={onPress} accessibilityRole="button" style={({ pressed }) => [s.row, pressed && { opacity: 0.8 }]}>
      <View style={s.rowTop}>
        <Text style={s.ref}>{t.ref}</Text>
        <Badge label={st.label} bg={st.bg} fg={st.fg} />
      </View>
      <Text style={s.snippet} numberOfLines={2}>{t.text}</Text>
      <Text style={s.meta}>{t.name} · {when(t.created)}</Text>
    </Pressable>
  );
}

function Detail({ id, onBack }: { id: number; onBack: () => void }) {
  const [t, setT] = useState<TicketDetail | null>(null);
  const [error, setError] = useState('');
  const [running, setRunning] = useState(false);
  const [step, setStep] = useState(0);
  const [reply, setReply] = useState('');
  const [sending, setSending] = useState(false);
  const timers = useRef<ReturnType<typeof setTimeout>[]>([]);

  const fetchDetail = useCallback(async () => {
    const d = await api<TicketDetail>(`/api/agent/tickets/${id}`);
    setT(d);
    setReply(d.analysis?.draft ?? '');
  }, [id]);

  useEffect(() => {
    fetchDetail().catch((e) => setError(errorMessage(e)));
    return () => timers.current.forEach(clearTimeout);
  }, [fetchDetail]);

  async function analyze() {
    setError('');
    setRunning(true);
    setStep(1);
    timers.current = [setTimeout(() => setStep(2), 1800), setTimeout(() => setStep(3), 3600)];
    try {
      await api(`/api/agent/tickets/${id}/analyze`, { method: 'POST', timeoutMs: 90000 });
      await fetchDetail();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      timers.current.forEach(clearTimeout);
      setRunning(false);
      setStep(0);
    }
  }

  async function send() {
    setError('');
    setSending(true);
    try {
      await api(`/api/agent/tickets/${id}/send`, { method: 'POST', body: { reply } });
      await fetchDetail();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setSending(false);
    }
  }

  if (!t) {
    return (
      <Screen>
        <BackLink onPress={onBack} />
        {error ? <ErrorBox message={error} /> : <Hint>Chargement…</Hint>}
      </Screen>
    );
  }

  const st = STATUT[t.status];
  const a = t.analysis;
  const replied = t.status === 'replied';

  return (
    <Screen>
      <BackLink onPress={onBack} />
      <View style={s.head}>
        <Text style={s.headRef}>{t.ref}</Text>
        <Badge label={st.label} bg={st.bg} fg={st.fg} />
      </View>

      <Card>
        <Text style={s.meta}>Lettre de {t.name} · reçue le {when(t.created)}</Text>
        <Text style={s.letter}>{t.text}</Text>
        {!a ? (
          <>
            <Btn label="Analyser avec le RAG" onPress={analyze} loading={running} color={C.blue} />
            <Stages step={running ? step : 0} />
          </>
        ) : null}
        {error ? <ErrorBox message={error} /> : null}
      </Card>

      {a ? <AnalysisView a={a} /> : null}

      {replied ? (
        <Card style={s.sent}>
          <Badge label={`Envoyée le ${when(t.replied)}`} bg={STATUT.replied.bg} fg={STATUT.replied.fg} />
          <Text style={s.sentText}>{t.reply}</Text>
        </Card>
      ) : a ? (
        <Card color={C.mint}>
          <Title>Réponse au client</Title>
          <Text style={s.replyHint}>
            {a.draft ? "Brouillon généré : relis-le et corrige-le avant d'envoyer." : 'Aucun brouillon proposé : écris toi-même la réponse au client.'}
          </Text>
          <Field label="" value={reply} onChangeText={setReply} multiline placeholder="Écris ta réponse au client…" style={s.replyField} />
          <Btn label="Envoyer au client" onPress={send} loading={sending} />
          <Text style={s.replyHint}>Le client verra ce texte dans son espace.</Text>
        </Card>
      ) : null}
    </Screen>
  );
}

function AnalysisView({ a }: { a: Analysis }) {
  const level = a.confidence ?? 'good';
  const [best, ...rest] = a.cases;
  const note = (
    <Card>
      <Title>Note pour l'agent</Title>
      <View style={s.noteBody}>
        {a.raw ? <RichBlock text={a.raw} /> : (
          <>
            <Text style={s.noteHead}>Résumé</Text>
            <RichBlock text={a.summary} />
            <Text style={s.noteHead}>Pistes de traitement</Text>
            <RichBlock text={a.steps} />
          </>
        )}
      </View>
    </Card>
  );

  if (level === 'none' || !best) {
    return (
      <>
        <Notice bg={C.errBg} fg={C.errText} message="Aucun dossier assez proche dans l'historique. L'assistant n'a pas de référence fiable : traite cette réclamation manuellement." />
        {note}
      </>
    );
  }

  return (
    <>
      <Card>
        <View style={s.casesHead}>
          <Title>Dossiers qui lui ressemblent</Title>
          <Badge label={level === 'weak' ? 'Confiance faible' : 'Bon rapprochement'}
            bg={level === 'weak' ? '#FFF1C9' : '#C9F7EA'} fg={level === 'weak' ? '#7A4E00' : '#057A5B'} />
        </View>
        {level === 'weak' ? (
          <View style={s.warn}>
            <Text style={s.warnText}>Rapprochement faible : ces dossiers ressemblent peu à la réclamation. Vérifie-les avant de t'y fier.</Text>
          </View>
        ) : null}
        <CaseBest c={best} />
        <View style={s.others}>{rest.map((c) => <CaseRow key={c.id} c={c} />)}</View>
      </Card>
      {note}
    </>
  );
}

function CaseBest({ c }: { c: CaseItem }) {
  const [open, setOpen] = useState(false);
  const o = outcome(c.response);
  return (
    <View style={s.best}>
      <View style={s.bestTop}>
        <Gauge value={c.similarity} size={72} color={C.yellow} fill="rgba(255,255,255,0.15)" textColor="#fff" />
        <View style={s.flex}>
          <Text style={s.bestMeta}>Meilleur rapprochement · dossier {c.id}</Text>
          <Text style={s.bestMeta}>{c.company}, {c.date.slice(0, 4)}</Text>
        </View>
      </View>
      <Text style={s.bestIssue}>{c.issue}</Text>
      <Badge label={o.label} bg={o.bg} fg={o.fg} />
      <Pressable onPress={() => setOpen(!open)}><Text style={s.toggleLight}>{open ? '– Masquer' : '+ Lire la réclamation'}</Text></Pressable>
      {open ? <Text style={s.excerptLight}>{c.text}</Text> : null}
    </View>
  );
}

function CaseRow({ c }: { c: CaseItem }) {
  const [open, setOpen] = useState(false);
  const o = outcome(c.response);
  return (
    <View style={s.caseRow}>
      <View style={s.bestTop}>
        <Gauge value={c.similarity} size={52} color={C.violet} fill="#fff" textColor={C.ink} />
        <View style={s.flex}>
          <Text style={s.caseIssue}>{c.issue}</Text>
          <Text style={s.meta}>Dossier {c.id} · {c.company}, {c.date.slice(0, 4)}</Text>
        </View>
      </View>
      <Badge label={o.label} bg={o.bg} fg={o.fg} />
      <Pressable onPress={() => setOpen(!open)}><Text style={s.toggle}>{open ? '– Masquer' : '+ Lire la réclamation'}</Text></Pressable>
      {open ? <Text style={s.excerpt}>{c.text}</Text> : null}
    </View>
  );
}

const s = StyleSheet.create({
  flex: { flex: 1 },
  row: { backgroundColor: C.white, borderRadius: 24, padding: 18, gap: 8 },
  rowTop: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  ref: { fontFamily: F.display, fontSize: 15, letterSpacing: -0.5, color: C.ink },
  snippet: { fontSize: 15, color: C.ink, lineHeight: 21 },
  meta: { fontSize: 13, color: C.muted },
  head: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingHorizontal: 4 },
  headRef: { fontFamily: F.displayBold, fontSize: 26, letterSpacing: -1.5, color: C.ink },
  letter: { fontSize: 17, lineHeight: 24, color: C.ink, marginTop: 8 },
  casesHead: { gap: 8, marginBottom: 12 },
  warn: { backgroundColor: '#FFF1C9', borderRadius: 16, padding: 12, marginBottom: 12 },
  warnText: { color: '#7A4E00', fontWeight: '600', lineHeight: 20 },
  best: { backgroundColor: C.violet, borderRadius: 24, padding: 18, gap: 10 },
  bestTop: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  bestMeta: { color: 'rgba(255,255,255,0.85)', fontSize: 13, lineHeight: 18 },
  bestIssue: { fontFamily: F.display, fontSize: 14, letterSpacing: -0.4, color: '#fff', lineHeight: 21 },
  toggleLight: { color: '#fff', fontWeight: '700', fontSize: 14, marginTop: 2 },
  excerptLight: { color: '#fff', backgroundColor: 'rgba(255,255,255,0.14)', borderRadius: 14, padding: 12, fontSize: 14, lineHeight: 20 },
  others: { gap: 8, marginTop: 8 },
  caseRow: { backgroundColor: C.bg, borderRadius: 20, padding: 14, gap: 8 },
  caseIssue: { fontWeight: '700', fontSize: 15, color: C.ink, lineHeight: 20 },
  toggle: { color: C.blue, fontWeight: '700', fontSize: 14 },
  excerpt: { backgroundColor: C.white, borderRadius: 14, padding: 12, fontSize: 14, lineHeight: 20, color: C.ink },
  noteBody: { marginTop: 12, gap: 10 },
  noteHead: { fontFamily: F.display, fontSize: 13, letterSpacing: -0.3, color: C.ink, marginTop: 6 },
  replyHint: { fontSize: 14, color: C.ink, marginTop: 8, lineHeight: 20 },
  replyField: { minHeight: 180 },
  sent: { borderWidth: 3, borderColor: C.mint, gap: 10 },
  sentText: { fontSize: 16, lineHeight: 23, color: C.ink },
});