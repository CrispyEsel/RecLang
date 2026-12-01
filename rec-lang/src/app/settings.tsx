import { router, Stack } from 'expo-router';
import { useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Switch, Text, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { COLORS, FONT } from '@/constants/reclang';
import { getChildId, getShowWord, setChildId, setShowWord } from '@/lib/session';

export default function SettingsScreen() {
  const [id, setId] = useState(getChildId());
  const [word, setWord] = useState(getShowWord());

  function save() {
    setChildId(id);
    setShowWord(word);
    router.replace('/');
  }

  return (
    <View style={styles.container}>
      <Stack.Screen options={{ headerShown: false }} />
      <SafeAreaView style={styles.flex}>
        {/* keeps the buttons reachable when the on-screen keyboard is open */}
        <KeyboardAvoidingView style={styles.flex} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
          <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
            <Text style={styles.title}>Settings</Text>

            <View style={styles.field}>
              <Text style={styles.label}>Child ID</Text>
              <TextInput
                value={id}
                onChangeText={setId}
                onSubmitEditing={save}
                accessibilityLabel="Child ID"
                autoCapitalize="characters"
                autoCorrect={false}
                maxLength={20}
                style={styles.input}
              />
              <Text style={styles.hint}>Use a code, not the child&apos;s name.</Text>
            </View>

            <View style={styles.switchRow}>
              <Text style={styles.label}>Show the word</Text>
              <Switch
                value={word}
                onValueChange={setWord}
                accessibilityLabel="Show the word"
                trackColor={{ false: '#6B7280', true: COLORS.button }}
                thumbColor="white"
              />
            </View>

            <Pressable onPress={save} style={[styles.button, styles.primary]}>
              <Text style={styles.buttonText}>Save</Text>
            </Pressable>
            <Pressable onPress={() => router.replace('/')} style={[styles.button, styles.outline]}>
              <Text style={styles.buttonText}>Cancel</Text>
            </Pressable>
          </ScrollView>
        </KeyboardAvoidingView>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  flex: { flex: 1 },
  content: { flexGrow: 1, alignItems: 'center', justifyContent: 'center', gap: 24, padding: 24 },
  title: { color: COLORS.text, fontFamily: FONT, fontSize: 64, lineHeight: 76 },
  field: { width: '100%', maxWidth: 488, gap: 8 },
  label: { color: COLORS.text, fontFamily: FONT, fontSize: 32, lineHeight: 40 },
  input: { height: 80, borderRadius: 10, paddingHorizontal: 20, backgroundColor: 'white', color: COLORS.background, fontFamily: FONT, fontSize: 36 },
  switchRow: { width: '100%', maxWidth: 488, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  hint: { color: COLORS.text, fontFamily: FONT, fontSize: 18, lineHeight: 24 },
  button: { width: '100%', maxWidth: 488, height: 88, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  primary: { backgroundColor: COLORS.button },
  outline: { borderWidth: 2, borderColor: COLORS.button },
  buttonText: { color: 'white', fontFamily: FONT, fontSize: 40, lineHeight: 48 },
});