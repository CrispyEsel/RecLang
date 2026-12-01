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

// Tries every waiting session again. Returns true when nothing is left unsaved.
// The backend ignores a session it already has, so retrying is safe.
export async function saveUnsaved(): Promise<boolean> {
  for (const session of [...unsaved]) {
    if (!(await send(session))) {
      return false;
    }
    unsaved = unsaved.filter((other) => other.session_id !== session.session_id);
  }
  return true;
}

export function saveSession(session: Session) {
  unsaved.push(session);
  return saveUnsaved();
}
