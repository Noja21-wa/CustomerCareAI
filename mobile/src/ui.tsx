import React, { useEffect, useRef } from 'react';
import {
  ActivityIndicator, Animated, KeyboardAvoidingView, Platform, Pressable, RefreshControl, ScrollView,
  StyleSheet, Text, TextInput, TextInputProps, View, ViewStyle,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { C, F, R } from './theme';

type ScreenProps = { children: React.ReactNode; refreshing?: boolean; onRefresh?: () => void };
export function Screen({ children, refreshing, onRefresh }: ScreenProps) {
  return (
    <SafeAreaView style={s.safe} edges={['top']}>
      <KeyboardAvoidingView style={s.flex} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView
          contentContainerStyle={s.scroll}
          keyboardShouldPersistTaps="handled"
          refreshControl={onRefresh ? <RefreshControl refreshing={!!refreshing} onRefresh={onRefresh} tintColor={C.ink} /> : undefined}>
          {children}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

type BandProps = { title: string; text: string; who: string; color: string; light?: boolean };
export function Band({ title, text, who, color, light }: BandProps) {
  const fg = light ? '#fff' : C.ink;
  return (
    <View style={[s.band, { backgroundColor: color }]}>
      <View style={[s.who, { backgroundColor: light ? 'rgba(255,255,255,0.2)' : 'rgba(20,17,46,0.12)' }]}>
        <Text style={[s.whoText, { color: fg }]}>{who}</Text>
      </View>
      <Text style={[s.bandTitle, { color: fg }]}>{title}</Text>
      <Text style={[s.bandText, { color: fg }]}>{text}</Text>
    </View>
  );
}

export function Card({ children, color, style }: { children: React.ReactNode; color?: string; style?: ViewStyle }) {
  return <View style={[s.card, color ? { backgroundColor: color } : null, style]}>{children}</View>;
}

export function Title({ children, color }: { children: React.ReactNode; color?: string }) {
  return <Text style={[s.title, color ? { color } : null]}>{children}</Text>;
}

export function Hint({ children }: { children: React.ReactNode }) {
  return <Text style={s.hint}>{children}</Text>;
}

type BtnProps = { label: string; onPress: () => void; color?: string; textColor?: string; disabled?: boolean; loading?: boolean };
export function Btn({ label, onPress, color = C.ink, textColor = '#fff', disabled, loading }: BtnProps) {
  const off = disabled || loading;
  return (
    <Pressable
      onPress={onPress}
      disabled={off}
      accessibilityRole="button"
      style={({ pressed }) => [s.btn, { backgroundColor: color, opacity: off ? 0.6 : 1, transform: [{ scale: pressed ? 0.97 : 1 }] }]}>
      {loading ? <ActivityIndicator color={textColor} /> : <Text style={[s.btnText, { color: textColor }]}>{label}</Text>}
    </Pressable>
  );
}

export function BackLink({ onPress }: { onPress: () => void }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button" style={s.back}>
      <Text style={s.backText}>‹ Retour à la liste</Text>
    </Pressable>
  );
}

export function Pill({ label, onPress }: { label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [s.pill, pressed && { opacity: 0.7 }]}>
      <Text style={s.pillText}>{label}</Text>
    </Pressable>
  );
}

export function Field({ label, style, ...rest }: TextInputProps & { label: string }) {
  return (
    <View style={s.fieldWrap}>
      <Text style={s.label}>{label}</Text>
      <TextInput placeholderTextColor="#9A97B8" {...rest} style={[s.field, rest.multiline ? s.multi : null, style]} />
    </View>
  );
}

export function ErrorBox({ message }: { message: string }) {
  return (
    <View style={s.err}>
      <Text style={s.errText}>{message}</Text>
    </View>
  );
}

export function Notice({ message, bg, fg }: { message: string; bg: string; fg: string }) {
  return (
    <View style={[s.notice, { backgroundColor: bg }]}>
      <Text style={[s.noticeText, { color: fg }]}>{message}</Text>
    </View>
  );
}

export function Badge({ label, bg, fg }: { label: string; bg: string; fg: string }) {
  return (
    <View style={[s.badge, { backgroundColor: bg }]}>
      <Text style={[s.badgeText, { color: fg }]}>{label}</Text>
    </View>
  );
}

// Score de similarité dans un cercle.
export function Gauge({ value, size = 64, color, fill, textColor }: { value: number; size?: number; color: string; fill: string; textColor: string }) {
  return (
    <View style={{
      width: size, height: size, borderRadius: size / 2, borderWidth: Math.max(4, Math.round(size / 10)),
      borderColor: color, backgroundColor: fill, alignItems: 'center', justifyContent: 'center',
    }}>
      <Text style={{ fontFamily: F.display, fontSize: size / 4.4, color: textColor }}>{value.toFixed(2).replace('.', ',')}</Text>
    </View>
  );
}

// Les trois étapes du RAG. step = 0 : repos (toutes allumées), 1 à 3 : étape en cours.
const STAGES = [
  { label: '1 Retrieval', bg: C.blue, fg: '#fff' },
  { label: '2 Augmentation', bg: C.pink, fg: '#fff' },
  { label: '3 Generation', bg: C.yellow, fg: C.ink },
];

function StageChip({ index, step }: { index: number; step: number }) {
  const lit = step === 0 || step >= index + 1;
  const current = step === index + 1;
  const opacity = useRef(new Animated.Value(lit ? 1 : 0.3)).current;
  const lift = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    Animated.timing(opacity, { toValue: lit ? 1 : 0.3, duration: 350, useNativeDriver: true }).start();
    Animated.spring(lift, { toValue: current ? -4 : 0, useNativeDriver: true }).start();
  }, [lit, current, opacity, lift]);
  const st = STAGES[index];
  return (
    <Animated.View style={[s.chip, { backgroundColor: st.bg, opacity, transform: [{ translateY: lift }] }]}>
      <Text style={[s.chipText, { color: st.fg }]}>{st.label}</Text>
    </Animated.View>
  );
}

export function Stages({ step }: { step: number }) {
  return (
    <View style={s.chips}>
      {STAGES.map((_, i) => <StageChip key={i} index={i} step={step} />)}
    </View>
  );
}

const s = StyleSheet.create({
  flex: { flex: 1 },
  safe: { flex: 1, backgroundColor: C.bg },
  scroll: { padding: 14, paddingBottom: 40, gap: 12 },
  band: { borderRadius: R.band, padding: 24, gap: 10 },
  who: { alignSelf: 'flex-start', borderRadius: R.pill, paddingHorizontal: 14, paddingVertical: 5 },
  whoText: { fontWeight: '700', fontSize: 13 },
  bandTitle: { fontFamily: F.displayBold, fontSize: 25, letterSpacing: -1.2, lineHeight: 31 },
  bandText: { fontSize: 15, lineHeight: 21 },
  card: { backgroundColor: C.white, borderRadius: R.card, padding: 22 },
  title: { fontFamily: F.display, fontSize: 16, letterSpacing: -0.6, color: C.ink, lineHeight: 22 },
  hint: { fontSize: 14, color: C.muted, marginTop: 6, lineHeight: 20 },
  btn: { borderRadius: R.pill, paddingVertical: 16, paddingHorizontal: 26, alignItems: 'center', marginTop: 18 },
  btnText: { fontFamily: F.display, fontSize: 13 },
  back: { alignSelf: 'flex-start', paddingVertical: 6, paddingHorizontal: 4 },
  backText: { fontWeight: '700', fontSize: 15, color: C.blue },
  pill: { backgroundColor: C.bg, borderRadius: R.pill, paddingHorizontal: 14, paddingVertical: 7 },
  pillText: { fontWeight: '600', fontSize: 14, color: C.ink },
  fieldWrap: { marginTop: 14 },
  label: { fontWeight: '700', fontSize: 14, color: C.ink, marginBottom: 6 },
  field: { borderWidth: 2, borderColor: C.line, borderRadius: R.field, paddingHorizontal: 16, paddingVertical: 12, fontSize: 16, color: C.ink, backgroundColor: C.white },
  multi: { minHeight: 140, textAlignVertical: 'top' },
  err: { backgroundColor: C.errBg, borderRadius: 16, padding: 14, marginTop: 14 },
  errText: { color: C.errText, fontWeight: '600', lineHeight: 20 },
  notice: { borderRadius: 16, padding: 14, marginBottom: 12 },
  noticeText: { fontWeight: '600', lineHeight: 20 },
  badge: { alignSelf: 'flex-start', borderRadius: R.pill, paddingHorizontal: 12, paddingVertical: 3 },
  badgeText: { fontWeight: '700', fontSize: 12 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 14 },
  chip: { borderRadius: R.pill, paddingHorizontal: 14, paddingVertical: 8 },
  chipText: { fontWeight: '700', fontSize: 13 },
});