import { IntelOneMono_400Regular, useFonts } from '@expo-google-fonts/intel-one-mono';
import { router, Stack } from 'expo-router';
import { useEffect, useState } from 'react';
import { Pressable, StyleProp, StyleSheet, Text, TextStyle, View, ViewStyle } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { COLORS, FONT } from '@/constants/reclang';
import { getChildId, loadProgress, Progress } from '@/lib/session';

// This the menu button component on the Home Screen.  
function MenuButton({ label, note, onPress, big }: { label: string; note?: string; onPress: () => void; big: boolean }) {
  let sizeStyle: StyleProp<ViewStyle> = styles.small;
  let textStyle: StyleProp<TextStyle> = styles.smallText;
  if (big) {
    sizeStyle = styles.large;
    textStyle = styles.largeText;
  }

  return (
    <Pressable
      onPress={onPress}
      style={({ pressed }) => [styles.button, sizeStyle, pressed && styles.pressed]}>
      <Text style={[styles.buttonText, textStyle]} adjustsFontSizeToFit numberOfLines={1}>{label}</Text>
      {!!note && <Text style={styles.note}>{note}</Text>}
    </Pressable>
  );
}

// This is the home screen component. 
export default function StartScreen() {
  const [fontLoaded] = useFonts({
    IntelOneMono: IntelOneMono_400Regular,
  });

  const [progress, setProgress] = useState<Record<string, Progress>>({});

  useEffect(() => {
    const id = getChildId();
    if (id) {
      // only the labels depend on this; the test screen reports server problems itself
      loadProgress(id)
        .then(setProgress)
        .catch((error) => console.error(`PROGRESS ERROR: ${error}`));
    }
  }, []);

  function note(version: string) {
    const item = progress[version];
    if (!item) {
      return '';
    }
    if (item.remaining_ids.length === 0) {
      return 'Completed';
    }
    return `Resume: ${item.done} of ${item.total} done`;
  }

  if (!fontLoaded) {
    return null;
  }

  // The test screen shows its own error if the backend can't be reached
  function startTest(version: string) {
    router.replace({ pathname: '/comparison', params: { version } });
  }

  return (
    <View style={styles.container}>
      <Stack.Screen options={{ headerShown: false }} />
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.topBar}>
          <Text style={styles.childId}>Child ID: {getChildId() || 'not set'}</Text>
          <MenuButton big={false} label="Settings" onPress={() => router.replace('/settings')} />
        </View>

        <View style={styles.heroSection}>
          <Text style={styles.title} adjustsFontSizeToFit numberOfLines={1}>
            RecLang
          </Text>
        </View>

        <View style={styles.buttonStack}>
            <MenuButton big label="Image" note={note('real')} onPress={() => startTest('real')} />
            <MenuButton big label="Animated" note={note('animated')} onPress={() => startTest('animated')} />
            <MenuButton big label="Animated + Text" note={note('animated_text')} onPress={() => startTest('animated_text')} />
        </View>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  safeArea: { flex: 1, paddingHorizontal: 24, alignItems: 'center' },
  topBar: { alignSelf: 'stretch', flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12, paddingTop: 16 },
  childId: { flexShrink: 1, color: COLORS.text, fontFamily: FONT, fontSize: 24, lineHeight: 32 },
  heroSection: { flex: 1, alignSelf: 'stretch', alignItems: 'center', justifyContent: 'center' },
  title: { color: COLORS.text, fontFamily: FONT, fontSize: 104, lineHeight: 120, textAlign: 'center' },
  buttonStack: { alignSelf: 'stretch', alignItems: 'center', gap: 50, paddingBottom: 40 },
  button: { backgroundColor: COLORS.button, borderRadius: 10, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 16 },
  pressed: { backgroundColor: COLORS.buttonPressed },
  buttonText: { color: 'white', fontFamily: FONT, textAlign: 'center' },
  small: { width: 236, height: 77 },
  smallText: { fontSize: 40, lineHeight: 48 },
  large: { width: '100%', maxWidth: 488, height: 122 },
  largeText: { fontSize: 52, lineHeight: 62 },
  note: { color: 'white', fontFamily: FONT, fontSize: 22, lineHeight: 28 },
});