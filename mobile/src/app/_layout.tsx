import { Unbounded_600SemiBold, Unbounded_800ExtraBold, useFonts } from '@expo-google-fonts/unbounded';
import { Tabs } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { View } from 'react-native';

import { C, F } from '@/theme';

function Dot({ color, focused }: { color: string; focused: boolean }) {
  const size = focused ? 16 : 11;
  return <View style={{ width: size, height: size, borderRadius: size / 2, backgroundColor: color }} />;
}

export default function Layout() {
  const [loaded] = useFonts({ Unbounded_600SemiBold, Unbounded_800ExtraBold });
  if (!loaded) return null;

  return (
    <>
      <StatusBar style="dark" />
      <Tabs
        screenOptions={{
          headerShown: false,
          tabBarActiveTintColor: C.ink,
          tabBarInactiveTintColor: C.muted,
          tabBarStyle: { backgroundColor: C.white, borderTopWidth: 0, height: 78, paddingTop: 8 },
          tabBarLabelStyle: { fontWeight: '700', fontSize: 12 },
        }}>
        <Tabs.Screen name="index" options={{ title: 'Client', tabBarIcon: ({ focused }) => <Dot color={C.yellow} focused={focused} /> }} />
        <Tabs.Screen name="agent" options={{ title: 'Agent', tabBarIcon: ({ focused }) => <Dot color={C.blue} focused={focused} /> }} />
        <Tabs.Screen name="quality" options={{ title: 'Qualité', tabBarIcon: ({ focused }) => <Dot color={C.violet} focused={focused} /> }} />
      </Tabs>
    </>
  );
}