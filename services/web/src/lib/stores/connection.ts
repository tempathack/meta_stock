import { create } from "zustand";

export type ConnectionStatus =
  | "live"
  | "idle"
  | "reconnecting"
  | "disconnected";

export const IDLE_AFTER_MS = 30_000;

interface ConnectionState {
  status: ConnectionStatus;
  lastEventAt: number | null;
  setStatus: (s: ConnectionStatus) => void;
  recordEvent: () => void;
  evaluateIdle: (nowMs?: number) => void;
}

export const useConnectionStore = create<ConnectionState>((set, get) => ({
  status: "reconnecting",
  lastEventAt: null,
  setStatus: (s) => set({ status: s }),
  recordEvent: () => {
    set({ lastEventAt: Date.now(), status: "live" });
  },
  evaluateIdle: (nowMs = Date.now()) => {
    const { status, lastEventAt } = get();
    if (status === "live" && lastEventAt !== null && nowMs - lastEventAt >= IDLE_AFTER_MS) {
      set({ status: "idle" });
    }
  },
}));
