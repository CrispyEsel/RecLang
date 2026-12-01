import { API_URL } from '@/constants/api';

const SAVE_ATTEMPTS = 3;
const TIMEOUT_MS = 4000;

// Kept in memory only: after the app restarts the researcher has to enter the ID again,
// so an old child's ID can't silently carry over to a new child.
let childId = '';
export const getChildId = () => childId;
export const setChildId = (id: string) => {
  childId = id.trim();
};

// Whether the word is written on screen in "Image" and "Animated". Resets when the app restarts.
let showWord = false;
export const getShowWord = () => showWord;
export const setShowWord = (value: boolean) => {
  showWord = value;
};

export type Progress = {
  session_id: string;
  started_at: string;
  round_trial_ids: number[];
  remaining_ids: number[];
  done: number;
  total: number;
  score: number;
};

// What this child has already finished, by version
export async function loadProgress(id: string): Promise<Record<string, Progress>> {
  await saveUnsaved(); // so answers still waiting on this iPad are counted
  const response = await fetchWithTimeout(`${API_URL}/progress/${encodeURIComponent(id)}`);
  if (!response.ok) {
    throw new Error(`Server answered ${response.status}`);
  }
  return response.json();
}

type Session = { session_id: string } & Record<string, unknown>;

// Sessions the backend hasn't confirmed yet. They are lost if the app is closed.
let unsaved: Session[] = [];

// fetch that gives up instead of hanging when the server can't be reached
export async function fetchWithTimeout(url: string, options: RequestInit = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timeout);
  }
}

async function send(session: Session): Promise<boolean> {
  for (let attempt = 1; attempt <= SAVE_ATTEMPTS; attempt++) {
    try {
      const response = await fetchWithTimeout(`${API_URL}/sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(session),
      });
      if (!response.ok) {
        throw new Error(`Server answered ${response.status}`);
      }
      return true;
    } catch (error) {
      console.error(`SAVE ERROR (attempt ${attempt}): ${error}`);
    }
  }
  return false;
}

async function sendWaiting(): Promise<boolean> {
  for (const session of [...unsaved]) {
    if (!(await send(session))) {
      return false;
    }
    // remove exactly what was sent; a newer copy of the same session stays in the list
    unsaved = unsaved.filter((other) => other !== session);
  }
  return true;
}

let queue: Promise<boolean> = Promise.resolve(true);

// Tries every waiting save again, one at a time. Returns true when nothing is left unsaved.
export function saveUnsaved(): Promise<boolean> {
  queue = queue.then(sendWaiting);
  return queue;
}

export function saveSession(session: Session) {
  // each copy holds all the answers so far, so it replaces an older one still waiting
  unsaved = [...unsaved.filter((other) => other.session_id !== session.session_id), session];
  return saveUnsaved();
}