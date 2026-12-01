import { router, Stack, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { COLORS, FONT } from '@/constants/reclang';
import { saveUnsaved } from '@/lib/session';

export default function PausedScreen() {
  const { version, done, total, child, saved } = useLocalSearchParams<{
    version: string;
    done: string;
    total: string;
    child: string;
    saved: string;
  }>();
  const [unsaved, setUnsaved] = useState(saved === 'no');
  const [saving, setSaving] = useState(false);

  async function saveAgain() {
    setSaving(true);
    setUnsaved(!(await saveUnsaved()));
    setSaving(false);
  }

  // Resuming needs a child ID and saved answers
  const canResume = !!child && !unsaved;

  return (
    <View style={styles.container}>
      <Stack.Screen options={{ headerShown: false }} />
      <SafeAreaView style={styles.safeArea}>
        <Text style={styles.title}>Paused</Text>
        <Text style={styles.message}>
          {done} of {total} done{child ? ` for ${child}` : ''}.
        </Text>

        {unsaved && <Text style={styles.warning}>Progress not saved. Keep the app open.</Text>}
        {!unsaved && !!child && <Text style={styles.message}>Progress saved.</Text>}
        {!child && <Text style={styles.message}>Without a child ID this test can&apos;t be resumed.</Text>}

        {unsaved && (
          <Pressable onPress={saveAgain} disabled={saving} style={[styles.button, styles.primary]}>
            <Text style={styles.buttonText}>{saving ? 'Saving...' : 'Save again'}</Text>
          </Pressable>
        )}
        {canResume && (
          <Pressable
            onPress={() => router.replace({ pathname: '/comparison', params: { version } })}
            style={[styles.button, styles.primary]}>
            <Text style={styles.buttonText}>Resume</Text>
          </Pressable>
        )}
        <Pressable onPress={() => router.replace('/')} style={[styles.button, styles.outline]}>
          <Text style={styles.buttonText}>Back to home</Text>
        </Pressable>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  safeArea: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 24, paddingHorizontal: 24 },
  title: { color: COLORS.text, fontFamily: FONT, fontSize: 64, lineHeight: 76 },
  message: { color: COLORS.text, fontFamily: FONT, fontSize: 28, lineHeight: 36, textAlign: 'center' },
  warning: { color: '#F0B44C', fontFamily: FONT, fontSize: 28, lineHeight: 36, textAlign: 'center' },
  button: { width: '100%', maxWidth: 488, height: 88, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  primary: { backgroundColor: COLORS.button },
  outline: { borderWidth: 2, borderColor: COLORS.button },
  buttonText: { color: 'white', fontFamily: FONT, fontSize: 40, lineHeight: 48 },
});