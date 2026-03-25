// src/app/login/page.tsx
"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Zap, Mail, Lock, ArrowRight, User } from "lucide-react";
import { authApi } from "@/lib/api";
import { useAppStore } from "@/store";

export default function LoginPage() {
  const router = useRouter();
  const setToken = useAppStore(s => s.setToken);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [form, setForm] = useState({ email: "", password: "", full_name: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState("");

  // Очистка ошибок при переключении Вход/Регистрация
  useEffect(() => {
    setError("");
  }, [mode]);

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(f => ({ ...f, [k]: e.target.value }));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(""); 
    setLoading(true);

    console.log(">>> Попытка отправки формы:", mode);

    try {
      const res = mode === "login"
        ? await authApi.login(form.email, form.password)
        : await authApi.register({
            email: form.email,
            password: form.password,
            full_name: form.full_name || "Пользователь"
          });

      console.log(">>> Ответ от бэкенда получен:", res.status);

      // Проверяем наличие токена в ответе (access_token от FastAPI или просто token)
      if (res.data && (res.data.access_token || res.data.token)) {
        const token = res.data.access_token || res.data.token;
        
        // 1. Сохраняем в Zustand (память приложения)
        setToken(token);
        
        // 2. Сохраняем в LocalStorage (для долговременного хранения)
        localStorage.setItem("token", token);
        localStorage.setItem("auth-token", token);
        
        // 3. Сохраняем в Cookies (для Middleware Next.js)
        document.cookie = `token=${token}; path=/; max-age=86400; SameSite=Lax`;
        document.cookie = `auth-token=${token}; path=/; max-age=86400; SameSite=Lax`;

        console.log(">>> Токен сохранен во всех хранилищах. Переходим в Dashboard...");
        
        // Используем window.location для полной перезагрузки контекста и обхода проблем с Middleware
        window.location.href = "/dashboard";
      } else {
        if (mode === "register") {
          setMode("login");
          setError("Регистрация успешна! Теперь войдите в аккаунт.");
        }
      }
    } catch (err: any) {
      console.error(">>> ОШИБКА ПРИ ОТПРАВКЕ:", err);
      const serverMessage = err?.response?.data?.detail;
      setError(typeof serverMessage === 'string' ? serverMessage : "Ошибка сервера. Проверьте консоль.");
    } finally { 
      setLoading(false); 
    }
  }

  return (
    <div className="min-h-screen bg-[#0a0a0a] flex items-center justify-center p-4 font-sans text-white relative overflow-hidden">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_50%,#1a1a1a_0%,#000_100%)]" />
      
      <div className="relative w-full max-w-sm">
        <div className="flex items-center justify-center gap-3 mb-8">
          <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center shadow-lg shadow-blue-500/30">
            <Zap size={20} className="text-white" fill="white" />
          </div>
          <span className="font-bold text-2xl tracking-tight">
            TG<span className="text-blue-500">Saas</span>
          </span>
        </div>

        <div className="bg-[#141414] border border-white/10 rounded-2xl p-8 shadow-2xl relative">
          <div className="flex gap-1 mb-6 bg-black/50 p-1 rounded-xl border border-white/5">
            {(["login", "register"] as const).map(m => (
              <button key={m} type="button" onClick={() => setMode(m)}
                className={`flex-1 py-2 rounded-lg text-sm font-medium transition-all ${
                  mode === m ? "bg-blue-600 text-white shadow-lg" : "text-gray-500 hover:text-gray-300"
                }`}
              >
                {m === "login" ? "Войти" : "Регистрация"}
              </button>
            ))}
          </div>

          <form onSubmit={submit} className="space-y-4">
            {mode === "register" && (
              <div className="animate-in fade-in slide-in-from-top-2 duration-300">
                <label className="text-[10px] font-bold text-gray-500 uppercase tracking-[0.1em] block mb-1.5 ml-1">Полное имя</label>
                <div className="relative">
                  <User size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-600" />
                  <input
                    type="text" required placeholder="Иван Иванов" value={form.full_name} onChange={set("full_name")}
                    className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 pl-10 text-sm focus:outline-none focus:border-blue-500 transition-all text-white"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="text-[10px] font-bold text-gray-500 uppercase tracking-[0.1em] block mb-1.5 ml-1">Email</label>
              <div className="relative">
                <Mail size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-600" />
                <input
                  type="email" required placeholder="you@example.com"
                  value={form.email} onChange={set("email")}
                  className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 pl-10 text-sm focus:outline-none focus:border-blue-500 transition-all text-white"
                />
              </div>
            </div>

            <div>
              <label className="text-[10px] font-bold text-gray-500 uppercase tracking-[0.1em] block mb-1.5 ml-1">Пароль</label>
              <div className="relative">
                <Lock size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-600" />
                <input
                  type="password" required minLength={8} placeholder="Минимум 8 символов"
                  value={form.password} onChange={set("password")}
                  className="w-full bg-black/40 border border-white/10 rounded-xl px-4 py-3 pl-10 text-sm focus:outline-none focus:border-blue-500 transition-all text-white"
                />
              </div>
            </div>

            {error && (
              <div className="bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-3 text-xs text-red-400">
                {error}
              </div>
            )}

            <button
              type="submit" disabled={loading}
              className="w-full bg-blue-600 hover:bg-blue-500 text-white font-bold py-3.5 rounded-xl flex items-center justify-center gap-2 transition-all shadow-xl shadow-blue-600/20 disabled:opacity-50 disabled:cursor-not-allowed mt-4"
            >
              {loading ? (
                <div className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Загрузка...</span>
                </div>
              ) : (
                <>
                  {mode === "login" ? "Войти в систему" : "Создать аккаунт"}
                  <ArrowRight size={16} />
                </>
              )}
            </button>
          </form>
        </div>
        <p className="text-center text-[10px] text-gray-600 mt-8 tracking-wider uppercase">
          Telegram Automation SaaS · 2026 Edition
        </p>
      </div>
    </div>
  );
}