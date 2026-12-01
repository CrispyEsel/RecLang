import Constants from 'expo-constants';

// Where the backend lives. Order of preference:
// 1. EXPO_PUBLIC_API_URL from rec-lang/.env.local (use this for a deployed server or tunnel mode)
// 2. The computer running "npx expo start", so a real iPad on the same Wi-Fi can reach it
// 3. This device itself (web and simulators)
const devHost = Constants.expoConfig?.hostUri?.split(':')[0];

export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? `http://${devHost ?? '127.0.0.1'}:8000`;
