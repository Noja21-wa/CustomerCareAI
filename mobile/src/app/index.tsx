import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { ApiError, api, TrackResult, when } from '@/api';
import { C, F, R } from '@/theme';
import { Band, Btn, Card, ErrorBox, Field, Hint, Pill, Screen, Title } from '@/ui';

const EXEMPLES: Record<string, string> = {
  'Rapport de crédit erroné': 'I found an incorrect late payment on my credit report and the credit bureau refuses to remove it.',
  'Appels de recouvrement': 'A debt collector calls me four times a day even after I asked them in writing to stop contacting me.',
  'Prêt immobilier': 'My mortgage servicer did not apply my payments correctly and now threatens foreclosure on my home.',
  'Frais bancaires': 'My bank charged overdraft fees on my checking account for a transaction that never cleared.',
};

export default function ClientScreen() {
  // dépôt
  const [name, setName] = useState('');
  const [text, setText] = useState('');
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState('');
  const [createdRef, setCreatedRef] = useState('');
  // suivi
  const [code, setCode] = useState('');
  const [tracking, setTracking] = useState(false);
  const [trackError, setTrackError] = useState('');
  const [result, setResult] = useState<TrackResult | null>(null);

  async function send() {
    setSendError('');
    setSending(true);
    try {
      const d = await api<{ ref: string }>('/api/tickets', { method: 'POST', body: { name, text } });
      setCreatedRef(d.ref);
      setCode(d.ref);
      setResult(null);
    } catch (e) {
      setSendError(e instanceof ApiError ? e.message : 'Erreur inattendue.');
    } finally {
      setSending(false);
    }
  }

  async function track() {
    setTrackError('');
    setResult(null);
    setTracking(true);
    try {
      setResult(await api<TrackResult>('/api/track/' + encodeURIComponent(code.trim())));
    } catch (e) {
      setTrackError(e instanceof ApiError ? e.message : 'Erreur inattendue.');
    } finally {
      setTracking(false);
    }
  }

  function again() {
    setText('');
    setCreatedRef('');
  }

  const replied = result?.status === 'replied';

  return (
    <Screen>
      <Band color={C.yellow} title="Espace client" who="Pour : le client"
        text="Dépose ta réclamation et suis son traitement. Tu recevras la réponse d'un conseiller ici même." />

      {createdRef ? (
        <Card color={C.mint}>
          <Title>Réclamation envoyée</Title>
          <Text style={s.after}>Un conseiller va l'examiner. Garde ce numéro pour suivre le traitement :</Text>
          <Text style={s.big}>{createdRef}</Text>
          <Btn label="Déposer une autre réclamation" onPress={again} />
        </Card>
      ) : (
        <Card>
          <Title>Déposer une réclamation</Title>
          <Hint>Décris le problème avec tes mots. Les données de démonstration étant américaines, écris en anglais.</Hint>
          <Field label="Ton prénom (facultatif)" value={name} onChangeText={setName} maxLength={60} autoComplete="given-name" />
          <Field label="Ta réclamation" value={text} onChangeText={setText} multiline
            placeholder="Ex. : A debt collector keeps calling me even after I asked them to stop…" />
          <View style={s.pills}>
            {Object.entries(EXEMPLES).map(([label, value]) => (
              <Pill key={label} label={label} onPress={() => setText(value)} />
            ))}
          </View>
          <Btn label="Envoyer ma réclamation" onPress={send} loading={sending} />
          {sendError ? <ErrorBox message={sendError} /> : null}
        </Card>
      )}

      <Card>
        <Title>Suivre ma réclamation</Title>
        <Hint>Entre ton numéro de suivi.</Hint>
        <Field label="Numéro" value={code} onChangeText={setCode} placeholder="CC-1001" autoCapitalize="characters" autoCorrect={false} />
        <Btn label="Voir" onPress={track} loading={tracking} color={C.yellow} textColor={C.ink} />
        {trackError ? <ErrorBox message={trackError} /> : null}

        {result ? (
          <View style={s.result}>
            <View style={s.stepper}>
              <Step label="Reçue" state="ok" />
              <Step label="En traitement" state={replied ? 'ok' : 'on'} />
              <Step label="Répondue" state={replied ? 'ok' : 'off'} />
            </View>
            <View style={s.quote}>
              <Text style={s.quoteHead}>{result.ref} · déposée le {when(result.created)}</Text>
              <Text style={s.quoteText}>{result.text}</Text>
            </View>
            {replied ? (
              <>
                <Text style={s.replyTitle}>Réponse de ton conseiller</Text>
                <View style={s.bubble}>
                  <Text style={s.bubbleText}>{result.reply}</Text>
                </View>
              </>
            ) : (
              <Hint>Un conseiller examine ta réclamation. Reviens consulter cette page plus tard.</Hint>
            )}
          </View>
        ) : null}
      </Card>
    </Screen>
  );
}

function Step({ label, state }: { label: string; state: 'ok' | 'on' | 'off' }) {
  const bg = state === 'ok' ? C.mint : state === 'on' ? C.ink : C.bg;
  const fg = state === 'on' ? '#fff' : state === 'ok' ? C.ink : C.muted;
  return (
    <View style={[s.step, { backgroundColor: bg }]}>
      <Text style={[s.stepText, { color: fg }]}>{label}</Text>
    </View>
  );
}

const s = StyleSheet.create({
  after: { fontSize: 15, color: C.ink, marginTop: 8, lineHeight: 21 },
  big: { fontFamily: F.displayBold, fontSize: 34, letterSpacing: -2, color: C.ink, marginVertical: 14 },
  pills: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 14 },
  result: { marginTop: 22 },
  stepper: { flexDirection: 'row', gap: 8 },
  step: { flex: 1, borderRadius: 16, paddingVertical: 12, alignItems: 'center' },
  stepText: { fontWeight: '700', fontSize: 12, textAlign: 'center' },
  quote: { backgroundColor: C.bg, borderRadius: 18, padding: 14, marginTop: 14 },
  quoteHead: { fontWeight: '700', fontSize: 13, color: C.ink, marginBottom: 4 },
  quoteText: { fontSize: 15, color: C.muted, lineHeight: 21 },
  replyTitle: { fontFamily: F.display, fontSize: 15, letterSpacing: -0.5, color: C.ink, marginTop: 20, marginBottom: 8 },
  bubble: { backgroundColor: C.mint, borderTopLeftRadius: R.card, borderTopRightRadius: R.card, borderBottomRightRadius: R.card, borderBottomLeftRadius: 8, padding: 20 },
  bubbleText: { fontSize: 16, lineHeight: 23, color: C.ink },
});