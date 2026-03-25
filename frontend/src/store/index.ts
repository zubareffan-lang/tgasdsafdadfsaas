// src/store/index.ts
import { create } from "zustand";

interface AppStore {
  token: string | null;
  setToken: (t: string | null) => void;
  logout: () => void;
}

export const useAppStore = create<AppStore>((set) => ({
  token: typeof window !== "undefined" ? localStorage.getItem("token") : null,

  setToken: (t) => {
    if (t) localStorage.setItem("token", t);
    else    localStorage.removeItem("token");
    set({ token: t });
  },

  logout: () => {
    localStorage.removeItem("token");
    set({ token: null });
    window.location.href = "/login";
  },
}));
