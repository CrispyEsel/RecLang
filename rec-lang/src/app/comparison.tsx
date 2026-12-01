import { createAudioPlayer, setAudioModeAsync } from 'expo-audio';
import { router, Stack, useLocalSearchParams } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { Image, Pressable, StyleProp, StyleSheet, Text, useWindowDimensions, View, ViewStyle } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { API_URL } from '@/constants/api';
import { COLORS, FONT } from '@/constants/reclang';
import { fetchWithTimeout, getChildId, getShowWord, loadProgress, saveSession } from '@/lib/session';

const SPEAKER_URL = `${API_URL}/image/speaker.png`;
const PREVIEW_MS = 5000;
const AUDIO_LIMIT_MS = 8000; // gives up if a recording never finishes
const RESPONSE_MS = 5000;

const PRESS_GREEN = '#34C759';

type Round = {
  id: number;
  version: string;
  word: string;
  category: string;
  prompt: string;
  audio: string | null;
  left: string;
  right: string;
  correct: string; // this will be 'left' or 'right', decided on backend
};

type Phase = 'preview' | 'prompt' | 'response';
type Status = 'loading' | 'ready' | 'empty' | 'error' | 'no_audio';
type Answer = 'target' | 'distractor' | 'none';

type TrialResult = {
  trial_id: number;
  word: string;
  category: string;
  target_side: string;
  response: Answer;
  reaction_ms: number | null; // from the first time the child could answer, replays included
  reaction_since_last_prompt_ms: number | null; // from the most recent prompt
  replays: number;
  audio_failed: boolean; // true means the child may not have heard the question
  show_word: boolean;
  answered_at: string;
};

export default function ComparisonScreen() {
  const { version } = useLocalSearchParams<{ version: string }>();
  const [showWordSetting] = useState(getShowWord);
  const wordEnabled = version === 'animated_text' || showWordSetting;
  const { width, height } = useWindowDimensions(); // updates when the screen rotates or resizes

  // The below states will be used to track their variables, set(variable) will setup its input
  const [rounds, setRounds] = useState<Round[]>([]);
  const [status, setStatus] = useState<Status>('loading');
  const [trialIndex, setTrialIndex] = useState(0);
  const [phase, setPhase] = useState<Phase>('preview');
  const [loadAttempt, setLoadAttempt] = useState(0); // changing this loads the rounds again

  const results = useRef<TrialResult[]>([]);
  const responseStart = useRef(0); // latest prompt
  const firstResponseStart = useRef<number | null>(null); // first prompt of this trial
  const answeredTrial = useRef(-1); // stops one trial from being recorded twice
  const sessionId = useRef(`${Date.now()}-${Math.random().toString(36).slice(2, 10)}`);
  const startedAt = useRef(new Date().toISOString());
  const childId = useRef(getChildId());
  const roundIds = useRef<number[]>([]); // every question in this round
  const before = useRef({ done: 0, score: 0 }); // answered in an earlier sitting
  const [stopping, setStopping] = useState(false);
  const replays = useRef(0);
  const audioFailed = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  function clearTimer() {
    if (timer.current !== null) {
      clearTimeout(timer.current);
      timer.current = null;
    }
  }

  // Play the question even if the iPad is set to silent
  useEffect(() => {
    setAudioModeAsync({ playsInSilentMode: true }).catch((error) => console.error(`AUDIO ERROR: ${error}`));
  }, []);

  // Get the list of rounds from the backend when the screen opens
  useEffect(() => {
    async function loadRounds() {
      try {
        // Pick up an unfinished round for this child. Without an ID there is nothing to resume.
        let ids = '';
        if (childId.current) {
          const progress = (await loadProgress(childId.current))[version];
          if (progress && progress.remaining_ids.length > 0) {
            sessionId.current = progress.session_id;
            startedAt.current = progress.started_at;
            roundIds.current = progress.round_trial_ids;
            before.current = { done: progress.done, score: progress.score };
            ids = progress.remaining_ids.join(',');
          }
        }
        const response = await fetchWithTimeout(`${API_URL}/tests/${version}/rounds?ids=${ids}`);
        if (!response.ok) {
          throw new Error('Could not load rounds');
        }
        const data = await response.json();
        if (!Array.isArray(data)) {
          throw new Error(`Backend said: ${JSON.stringify(data)}`);
        }
        if (data.length === 0) {
          setStatus('empty');
          return;
        }
        // Don't start a test that would have silent questions
        if (data.some((round: Round) => !round.audio)) {
          setStatus('no_audio');
          return;
        }
        if (!ids) {
          roundIds.current = data.map((round: Round) => round.id);
        }
        setRounds(data);
        setStatus('ready');
      } catch (error) {
        console.error(`BACKEND ERROR: ${error}`);
        setStatus('error');
      }
    }
    loadRounds();
  }, [version, loadAttempt]);

  // Runs each phase of a trial: preview -> prompt -> response
  useEffect(() => {
    if (status !== 'ready' || stopping) {
      return;
    }
    clearTimer();

    if (phase === 'preview') {
      timer.current = setTimeout(() => setPhase('prompt'), PREVIEW_MS);
    }

    // Say the question; taps only start counting when the recording ends
    let stopAudio = () => {};
    if (phase === 'prompt') {
      const player = createAudioPlayer(`${API_URL}${rounds[trialIndex].audio}`);
      const subscription = player.addListener('playbackStatusUpdate', (playback) => {
        if (playback.didJustFinish) {
          setPhase('response');
        }
      });
      stopAudio = () => {
        subscription.remove();
        player.remove();
      };
      timer.current = setTimeout(() => {
        console.error(`AUDIO ERROR: could not play "${rounds[trialIndex].prompt}"`);
        audioFailed.current = true;
        setPhase('response');
      }, AUDIO_LIMIT_MS);
      player.play();
    }

    if (phase === 'response') {
      responseStart.current = Date.now();
      if (firstResponseStart.current === null) {
        firstResponseStart.current = responseStart.current;
      }
      timer.current = setTimeout(() => finishTrial('none'), RESPONSE_MS);
    }

    return () => {
      clearTimer();
      stopAudio();
    };
  }, [phase, trialIndex, status, stopping]);

  function finishTrial(answer: Answer) {
    // A second tap can arrive before the screen updates (or while the last trial is saving)
    if (answeredTrial.current === trialIndex) {
      return;
    }
    answeredTrial.current = trialIndex;
    clearTimer();

    const current = rounds[trialIndex];
    let reaction: number | null = null;
    let reactionSinceLast: number | null = null;
    if (answer !== 'none') {
      const now = Date.now();
      reaction = now - (firstResponseStart.current ?? responseStart.current);
      reactionSinceLast = now - responseStart.current;
    }

    results.current.push({
      trial_id: current.id,
      word: current.word,
      category: current.category,
      target_side: current.correct,
      response: answer,
      reaction_ms: reaction,
      reaction_since_last_prompt_ms: reactionSinceLast,
      replays: replays.current,
      audio_failed: audioFailed.current,
      show_word: wordEnabled,
      answered_at: new Date().toISOString(),
    });

    const next = trialIndex + 1;
    if (next >= rounds.length) {
      endTest();
      return;
    }
    save(); // after every question, so stopping or closing the app loses nothing

    replays.current = 0;
    audioFailed.current = false;
    firstResponseStart.current = null;
    setTrialIndex(next);
    setPhase('preview');
  }

  function save() {
    return saveSession({
      session_id: sessionId.current,
      started_at: startedAt.current,
      participant_id: childId.current,
      version,
      round_trial_ids: roundIds.current,
      results: [...results.current],
    });
  }

  async function endTest() {
    const all = results.current;
    const score = before.current.score + all.filter((result) => result.response === 'target').length;
    const saved = await save();

    router.replace({
      pathname: '/finish',
      params: {
        score: String(score),
        total: String(before.current.done + all.length),
        saved: saved ? 'yes' : 'no',
      },
    });
  }

  // The researcher held the stop button. The question on screen is not recorded.
  async function stopTest() {
    if (stopping || answeredTrial.current === trialIndex) {
      return;
    }
    answeredTrial.current = trialIndex; // ignore any more taps
    setStopping(true);
    clearTimer();
    const saved = results.current.length > 0 ? await save() : true;
    const done = before.current.done + results.current.length;

    router.replace({
      pathname: '/paused',
      params: {
        version,
        done: String(done),
        total: String(before.current.done + rounds.length),
        child: childId.current,
        saved: saved ? 'yes' : 'no',
      },
    });
  }

  // Touches only count after the question has been "said"
  function handleTap(side: string) {
    if (phase !== 'response') {
      return;
    }
    let answer: Answer = 'distractor';
    if (side === rounds[trialIndex].correct) {
      answer = 'target';
    }
    finishTrial(answer);
  }

  // Plays the question again; the response window restarts when it ends
  function handleReplay() {
    if (phase !== 'response' || answeredTrial.current === trialIndex) {
      return;
    }
    replays.current += 1;
    setPhase('prompt');
  }

  // Wait for the rounds before drawing anything that uses them
  if (status !== 'ready') {
    return (
      <View style={[styles.container, styles.center]}>
        <Stack.Screen options={{ headerShown: false }} />
        {status === 'loading' && <Text style={styles.message}>Loading...</Text>}
        {status !== 'loading' && (
          <>
            <Text style={styles.errorTitle}>Can&apos;t load the test</Text>
            <Text style={styles.message}>
              {status === 'empty' && 'This version has no questions yet.'}
              {status === 'error' && 'Check that the server is running and the iPad is on the same Wi-Fi.'}
              {status === 'no_audio' && 'Question audio is missing. Run generate_audio.py on the server.'}
            </Text>
            <Pressable
              onPress={() => {
                setStatus('loading');
                setLoadAttempt(loadAttempt + 1);
              }}
              style={[styles.errorButton, styles.errorPrimary]}>
              <Text style={styles.errorButtonText}>Try again</Text>
            </Pressable>
            <Pressable onPress={() => router.replace('/')} style={[styles.errorButton, styles.errorOutline]}>
              <Text style={styles.errorButtonText}>Back to home</Text>
            </Pressable>
          </>
        )}
      </View>
    );
  }

  const current = rounds[trialIndex];
  const locked = phase !== 'response';
  // The word stays hidden during the preview so it doesn't give away the target early
  const showText = wordEnabled && phase !== 'preview';

  // Side by side when the screen is wider than tall, stacked otherwise
  const isLandscape = width > height;
  let layoutStyle: StyleProp<ViewStyle> = styles.imageColumn;
  let boxSizeStyle: StyleProp<ViewStyle> = styles.boxStacked;
  if (isLandscape) {
    layoutStyle = styles.imageRow;
    boxSizeStyle = styles.boxSideBySide;
  }

  return (
    <View style={styles.container}>
      <Stack.Screen options={{ headerShown: false }} />
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.topBar}>
          <View style={styles.topLeft}>
            <Pressable
              onPress={handleReplay}
              disabled={locked}
              accessibilityLabel="Play the question again"
              style={({ pressed }) => [styles.speaker, pressed && styles.speakerPressed, locked && styles.disabled]}>
              <Image
                source={{ uri: SPEAKER_URL }}
                style={styles.speakerImage}
                resizeMode="contain"
                onError={() => console.log(`Speaker image failed: ${SPEAKER_URL}`)}
              />
            </Pressable>
          </View>

          <View style={styles.topCenter}>
            {showText && <Text style={styles.topText}>Find: {current.word}</Text>}
          </View>

          <View style={styles.topRight}>
            <Text style={styles.topText}>
              {before.current.done + trialIndex + 1}/{before.current.done + rounds.length}
            </Text>
          </View>
        </View>

        <View style={styles.phaseBar}>
          {phase === 'preview' && <Text style={styles.phaseText}>Preview</Text>}
        </View>

        <View style={layoutStyle}>
          <Pressable
            onPress={() => handleTap('left')}
            style={({ pressed }) => [styles.imageBox, boxSizeStyle, pressed && !locked && styles.boxPressed]}>
            <Image key={`left-${trialIndex}`} source={{ uri: `${API_URL}${current.left}` }} style={styles.image} resizeMode="cover" />
          </Pressable>

          <Pressable
            onPress={() => handleTap('right')}
            style={({ pressed }) => [styles.imageBox, boxSizeStyle, pressed && !locked && styles.boxPressed]}>
            <Image key={`right-${trialIndex}`} source={{ uri: `${API_URL}${current.right}` }} style={styles.image} resizeMode="cover" />
          </Pressable>
        </View>

        <View style={styles.bottomBar}>
          <Pressable
            onLongPress={stopTest}
            delayLongPress={2000}
            accessibilityLabel="Hold to stop the test"
            style={({ pressed }) => [styles.stop, pressed && styles.stopPressed]}>
            <Text style={styles.stopText}>{stopping ? 'Saving...' : 'Hold to stop'}</Text>
          </Pressable>
        </View>
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: COLORS.background },
  center: { alignItems: 'center', justifyContent: 'center', gap: 24, padding: 24 },
  errorTitle: { color: COLORS.text, fontFamily: FONT, fontSize: 48, lineHeight: 58, textAlign: 'center' },
  errorButton: { width: '100%', maxWidth: 488, height: 88, borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
  errorPrimary: { backgroundColor: COLORS.button },
  errorOutline: { borderWidth: 2, borderColor: COLORS.button },
  errorButtonText: { color: 'white', fontFamily: FONT, fontSize: 36, lineHeight: 44 },
  safeArea: { flex: 1, paddingHorizontal: 24 },

  // Top bar: speaker on the left, "Find:" centered, trial counter on the right
  topBar: { flexDirection: 'row', alignItems: 'center', paddingTop: 16 },
  topLeft: { flex: 1, alignItems: 'flex-start' },
  topCenter: { alignItems: 'center' },
  topRight: { flex: 1, alignItems: 'flex-end' },
  topText: { color: COLORS.text, fontFamily: FONT, fontSize: 48, lineHeight: 58 },

  speaker: {
    width: 96,
    height: 96,
    alignItems: 'center',
    justifyContent: 'center',
  },
  speakerPressed: { transform: [{ scale: 0.9 }] },
  speakerImage: { width: 72, height: 72 },

  // "Preview" label; the bar keeps its height so the pictures don't jump when the label disappears
  phaseBar: { height: 56, alignItems: 'center', justifyContent: 'center' },
  phaseText: { color: COLORS.text, fontFamily: FONT, fontSize: 40, lineHeight: 50 },

  // Landscape: side by side
  imageRow: { flex: 1, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 40 },
  boxSideBySide: { flex: 1, maxWidth: 480 },

  // Portrait: stacked
  imageColumn: { flex: 1, flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 32 },
  boxStacked: { width: '100%', maxWidth: 480 },

  imageBox: {
    aspectRatio: 4 / 3,
    borderRadius: 15,
    overflow: 'hidden',
    backgroundColor: COLORS.button,
    borderWidth: 6,
    borderColor: 'transparent', // always has a border so the picture doesn't shift when it turns green
  },
  boxPressed: { borderColor: PRESS_GREEN },
  image: { width: '100%', height: '100%' },

  bottomBar: { alignItems: 'center', paddingVertical: 16 },
  stop: { borderWidth: 2, borderColor: COLORS.button, borderRadius: 10, paddingHorizontal: 32, paddingVertical: 12 },
  stopPressed: { backgroundColor: COLORS.button },
  stopText: { color: COLORS.text, fontFamily: FONT, fontSize: 24, lineHeight: 30, userSelect: 'none' },

  disabled: { opacity: 0.4 },
  message: { color: COLORS.text, fontFamily: FONT, fontSize: 32, lineHeight: 40, textAlign: 'center' },
});