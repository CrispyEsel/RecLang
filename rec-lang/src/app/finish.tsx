import { router, Stack, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { COLORS, FONT } from '@/constants/reclang';
import { saveUnsaved } from '@/lib/session';

export default function FinishScreen() {
  const { score, total, saved } = useLocalSearchParams<{ score: string; total: string; saved: string }>();
  const [unsaved, setUnsaved] = useState(saved === 'no');
  const [saving, setSaving] = useState(false);

  async function saveAgain() {
    setSaving(true);
    setUnsaved(!(await saveUnsaved()));
    setSaving(false);
  }

  return (
    <View style={styles.container}>
      <Stack.Screen options={{ headerShown: false }} />
      <SafeAreaView style={styles.safeArea}>
        <ScrollView style={styles.scroll} contentContainerStyle={styles.scrollContent}>
        <View style={styles.heroSection}>
          <Text style={styles.title} adjustsFontSizeToFit numberOfLines={1}>
            Finished!
          </Text>
        </View>

        <View style={styles.bottomSection}>
          <View style={[styles.box, styles.scoreBox]}>
            <Text style={styles.boxText}>
              Accuracy: {score}/{total}
            </Text>
          </View>

          {unsaved && (
            <>
              <View style={styles.warningBox}>
                <Text style={styles.warningText}>Results not saved. Tell the researcher.</Text>
              </View>
              <Pressable
                onPress={saveAgain}
                disabled={saving}
                style={({ pressed }) => [styles.box, styles.retake, pressed && styles.pressed]}>
                <Text style={styles.boxText}>{saving ? 'Saving...' : 'Save again'}</Text>
              </Pressable>
            </>
          )}

          <Pressable
            onPress={() => router.replace('/')}
            style={({ pressed }) => [styles.box, styles.retake, pressed && styles.pressed]}>
            <Text style={styles.boxText}>Retake</Text>
          </Pressable>
        </View>
        </ScrollView>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  safeArea: { flex: 1, paddingHorizontal: 24 },
  scroll: { flex: 1 },
  scrollContent: { flexGrow: 1, alignItems: 'center' },
  warningBox: { width: '100%', maxWidth: 575, borderWidth: 3, borderColor: '#F0B44C', borderRadius: 10, padding: 16 },
  warningText: { color: '#F0B44C', fontFamily: FONT, fontSize: 28, lineHeight: 36, textAlign: 'center' },
  heroSection: { flex: 1, alignSelf: 'stretch', alignItems: 'center', justifyContent: 'center' },
  title: { color: COLORS.text, fontFamily: FONT, fontSize: 104, lineHeight: 120, textAlign: 'center' },
  bottomSection: { alignSelf: 'stretch', alignItems: 'center', gap: 32, paddingBottom: 40 },
  box: { width: '100%', maxWidth: 575, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  scoreBox: { height: 121, backgroundColor: COLORS.scoreBox },
  retake: { height: 112, backgroundColor: COLORS.button },
  pressed: { backgroundColor: COLORS.buttonPressed },
  boxText: { color: 'white', fontFamily: FONT, fontSize: 60, lineHeight: 72 },
});