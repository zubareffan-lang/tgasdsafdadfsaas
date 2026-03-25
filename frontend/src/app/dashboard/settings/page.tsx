"use client";
import { useState, useEffect } from "react";
import { Settings, Key, Sparkles, Shield, User } from "lucide-react";
import { Card, Button, Input, SectionHeader } from "@/components/ui";
import DashboardLayout from "@/components/dashboard/Layout";
import { authApi } from "@/lib/api";

export default function SettingsPage() {
  const [user, setUser] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saved, setSaved] = useState(false);
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("gpt-4o-mini");

  useEffect(() => {
    async function loadProfile() {
      try {
        const res = await authApi.getMe();
        setUser(res.data);
        setApiKey(res.data.openai_api_key || "");
        setModel(res.data.ai_model || "gpt-4o-mini");
      } catch (err) { console.error(err); }
      finally { setLoading(false); }
    }
    loadProfile();
  }, []);

  async function save() {
    try {
      await authApi.updateProfile({ openai_api_key: apiKey, ai_model: model });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (err) { alert("Ошибка сохранения"); }
  }

  if (loading) return <DashboardLayout><div className="p-8">Загрузка...</div></DashboardLayout>;

  // Исправленное определение плана для отображения Enterprise
  const currentPlan = user?.plan?.toLowerCase() || 'free';

  return (
    <DashboardLayout>
      <div className="p-8 animate-slide-up max-w-2xl">
        <SectionHeader title="Настройки" subtitle="Конфигурация платформы и API-ключи" />

        {/* ПРОФИЛЬ */}
        <Card className="mb-4">
          <div className="flex items-center gap-3 mb-5">
            <User size={16} className="text-accent" />
            <h3 className="font-semibold text-text text-sm">Профиль</h3>
          </div>
          <div className="space-y-4">
            <Input label="Полное имя" defaultValue={user?.full_name} placeholder="Иван Иванов" />
            <Input label="Email" defaultValue={user?.email} placeholder="you@example.com" type="email" />
            <Input label="Новый пароль" placeholder="Оставьте пустым, если не хотите менять" type="password" />
          </div>
        </Card>

        {/* AI SETTINGS */}
        <Card className="mb-4">
          <div className="flex items-center gap-3 mb-5">
            <Sparkles size={16} className="text-accent" />
            <h3 className="font-semibold text-text text-sm">Настройки AI</h3>
          </div>
          <div className="space-y-4">
            <div className="space-y-1.5">
               <label className="text-xs font-medium text-text-muted uppercase tracking-wider block">API Key (OpenAI или Groq)</label>
               <input 
                 type="password" 
                 className="w-full bg-bg-3 border border-border rounded-lg px-3 py-2.5 text-sm text-text focus:outline-none focus:border-accent"
                 value={apiKey} 
                 onChange={(e) => setApiKey(e.target.value)} 
                 placeholder="sk-... или gsk_..."
               />
            </div>
            <div>
              <label className="text-xs font-medium text-text-muted uppercase tracking-wider block mb-1.5">Модель</label>
              <select 
                className="w-full bg-bg-3 border border-border rounded-lg px-3 py-2.5 text-sm text-text focus:outline-none focus:border-accent"
                value={model}
                onChange={(e) => setModel(e.target.value)}
              >
                <optgroup label="Groq (Бесплатно)">
                  <option value="llama-3.1-70b-versatile">Llama 3.1 70B</option>
                  <option value="llama-3.1-8b-instant">Llama 3.1 8B</option>
                </optgroup>
                <optgroup label="OpenAI (Платно)">
                  <option value="gpt-4o-mini">GPT-4o Mini</option>
                  <option value="gpt-4o">GPT-4o</option>
                  <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
                </optgroup>
              </select>
            </div>
          </div>
        </Card>

        {/* ЛИМИТЫ */}
        <Card className="mb-4">
          <div className="flex items-center gap-3 mb-5">
            <Shield size={16} className="text-teal" />
            <h3 className="font-semibold text-text text-sm">Лимиты и безопасность</h3>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-medium text-text-muted uppercase tracking-wider block mb-1.5">Комментариев в день</label>
              <input type="number" defaultValue={30} className="w-full bg-bg-3 border border-border rounded-lg px-3 py-2.5 text-sm text-text focus:outline-none focus:border-accent" />
            </div>
            <div>
              <label className="text-xs font-medium text-text-muted uppercase tracking-wider block mb-1.5">Реакций в день</label>
              <input type="number" defaultValue={100} className="w-full bg-bg-3 border border-border rounded-lg px-3 py-2.5 text-sm text-text focus:outline-none focus:border-accent" />
            </div>
          </div>
        </Card>

        {/* ТАРИФНЫЙ ПЛАН */}
        <Card className="mb-6">
          <div className="flex items-center gap-3 mb-4">
            <Key size={16} className="text-amber" />
            <h3 className="font-semibold text-text text-sm">Тарифный план: <span className="text-accent capitalize font-bold">{currentPlan}</span></h3>
          </div>
          <div className="grid grid-cols-3 gap-3">
            {[
              { id: "pro", plan: "Pro", price: "₽990/мес", features: "10 аккаунтов" },
              { id: "business", plan: "Business", price: "₽2 990/мес", features: "50 аккаунтов" },
              { id: "enterprise", plan: "Enterprise", price: "Договор", features: "Безлимит всего" },
            ].map(p => (
              <div 
                key={p.id} 
                className={`p-3 rounded-xl border transition-all ${currentPlan === p.id ? "bg-accent/10 border-accent" : "bg-bg-3 border-border opacity-50"}`}
              >
                <p className="font-semibold text-text text-sm">{p.plan}</p>
                <p className="text-accent text-xs font-bold mt-0.5">{p.price}</p>
                <p className="text-text-dim text-[10px] mt-1">{p.features}</p>
              </div>
            ))}
          </div>
        </Card>

        <Button onClick={save}>{saved ? "✓ Сохранено" : "Сохранить настройки"}</Button>
      </div>
    </DashboardLayout>
  );
}