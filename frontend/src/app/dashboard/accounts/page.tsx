// src/app/dashboard/accounts/page.tsx
"use client";
import { useState, useEffect } from "react";
import {
  Plus, Trash2, RefreshCw, Shield, Wifi, WifiOff,
  AlertTriangle, UserCheck, Server
} from "lucide-react";
import { accountsApi } from "@/lib/api";
import {
  Card, Badge, Button, SectionHeader, Input, Select,
  Table, Td, EmptyState
} from "@/components/ui";
import DashboardLayout from "@/components/dashboard/Layout";

type Account = {
  id: string; phone: string; username?: string;
  first_name?: string; status: string; last_seen?: string; proxy_id?: string;
};
type Proxy = { id: string; label?: string; host: string; port: number; protocol: string };

function ImportModal({ proxies, onClose, onSuccess }: {
  proxies: Proxy[]; onClose: () => void; onSuccess: () => void;
}) {
  const [form, setForm] = useState({ phone: "", api_id: "", api_hash: "", session_string: "", proxy_id: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState("");

  const set = (k: string) => (e: any) => setForm(f => ({ ...f, [k]: e.target.value }));

  async function submit() {
    if (!form.phone || !form.api_id || !form.api_hash || !form.session_string) {
      setError("Заполните все обязательные поля"); return;
    }
    setLoading(true); setError("");
    try {
      await accountsApi.importSession({
        ...form,
        api_id: parseInt(form.api_id),
        proxy_id: form.proxy_id || undefined,
      });
      onSuccess();
    } catch (e: any) {
      setError(e?.response?.data?.detail || "Ошибка импорта сессии");
    } finally { setLoading(false); }
  }

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-bg-2 border border-border rounded-2xl w-full max-w-lg animate-slide-up">
        <div className="p-6 border-b border-border flex items-center justify-between">
          <h2 className="font-display font-bold text-text">Импорт сессии</h2>
          <button onClick={onClose} className="text-text-muted hover:text-text transition-colors">✕</button>
        </div>
        <div className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Телефон *" placeholder="+79001234567" value={form.phone} onChange={set("phone")} />
            <Input label="API ID *"  placeholder="12345678"     type="number" value={form.api_id} onChange={set("api_id")} />
          </div>
          <Input label="API Hash *" placeholder="abc123..." value={form.api_hash} onChange={set("api_hash")} />
          <div>
            <label className="text-xs font-medium text-text-muted uppercase tracking-wider block mb-1.5">
              Session String *
            </label>
            <textarea
              rows={4}
              className="w-full bg-bg-3 border border-border rounded-lg px-3 py-2.5 text-xs text-text font-mono placeholder-text-dim focus:outline-none focus:border-accent transition-all resize-none"
              placeholder="1BQANOTEuMT..."
              value={form.session_string}
              onChange={e => setForm(f => ({ ...f, session_string: e.target.value }))}
            />
          </div>
          <Select label="Прокси (опционально)" value={form.proxy_id} onChange={set("proxy_id")}>
            <option value="">Без прокси</option>
            {proxies.map(p => (
              <option key={p.id} value={p.id}>{p.label || `${p.host}:${p.port}`}</option>
            ))}
          </Select>
          {error && <p className="text-xs text-red bg-red-muted px-3 py-2 rounded-lg">{error}</p>}
        </div>
        <div className="p-6 pt-0 flex gap-3 justify-end">
          <Button variant="ghost" onClick={onClose}>Отмена</Button>
          <Button onClick={submit} loading={loading}>Импортировать</Button>
        </div>
      </div>
    </div>
  );
}

function ProxyModal({ onClose, onSuccess }: { onClose: () => void; onSuccess: () => void }) {
  const [form, setForm] = useState({ label: "", protocol: "socks5", host: "", port: "", username: "", password: "" });
  const [loading, setLoading] = useState(false);
  const set = (k: string) => (e: any) => setForm(f => ({ ...f, [k]: e.target.value }));

  async function submit() {
    try {
      setLoading(true);
      await accountsApi.addProxy({ ...form, port: parseInt(form.port) });
      onSuccess();
    } catch(e) { console.error(e); }
    finally { setLoading(false); }
  }

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-bg-2 border border-border rounded-2xl w-full max-w-md animate-slide-up">
        <div className="p-6 border-b border-border flex items-center justify-between">
          <h2 className="font-display font-bold text-text">Добавить прокси</h2>
          <button onClick={onClose} className="text-text-muted hover:text-text">✕</button>
        </div>
        <div className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Input label="Название" placeholder="My Proxy" value={form.label} onChange={set("label")} />
            <Select label="Протокол" value={form.protocol} onChange={set("protocol")}>
              <option value="socks5">SOCKS5</option>
              <option value="http">HTTP</option>
              <option value="mtproto">MTProto</option>
            </Select>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div className="col-span-2">
              <Input label="Хост" placeholder="1.2.3.4" value={form.host} onChange={set("host")} />
            </div>
            <Input label="Порт" placeholder="1080" type="number" value={form.port} onChange={set("port")} />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <Input label="Логин" placeholder="user" value={form.username} onChange={set("username")} />
            <Input label="Пароль" type="password" placeholder="••••" value={form.password} onChange={set("password")} />
          </div>
        </div>
        <div className="p-6 pt-0 flex gap-3 justify-end">
          <Button variant="ghost" onClick={onClose}>Отмена</Button>
          <Button onClick={submit} loading={loading}>Добавить</Button>
        </div>
      </div>
    </div>
  );
}

export default function AccountsPage() {
  const [accounts, setAccounts]   = useState<Account[]>([]);
  const [proxies,  setProxies]    = useState<Proxy[]>([]);
  const [loading,  setLoading]    = useState(true);
  const [checking, setChecking]   = useState(false);
  const [showImport, setShowImport] = useState(false);
  const [showProxy,  setShowProxy]  = useState(false);
  const [tab, setTab]             = useState<"accounts" | "proxies">("accounts");

  async function load() {
    setLoading(true);
    const [acc, prx] = await Promise.all([accountsApi.list(), accountsApi.listProxies()]);
    setAccounts(acc.data); setProxies(prx.data);
    setLoading(false);
  }

  useEffect(() => { load(); }, []);

  async function healthCheck() {
    setChecking(true);
    try { await accountsApi.healthCheck(); await load(); }
    finally { setChecking(false); }
  }

  async function deleteAccount(id: string) {
    if (!confirm("Удалить аккаунт?")) return;
    await accountsApi.delete(id); await load();
  }

  const statusIcon = (s: string) => s === "active"
    ? <Wifi size={14} className="text-teal" />
    : s === "banned"
    ? <AlertTriangle size={14} className="text-red" />
    : <WifiOff size={14} className="text-text-muted" />;

  return (
    <DashboardLayout>
      <div className="p-8 animate-slide-up">
        <SectionHeader
          title="Аккаунты"
          subtitle="Управление Telegram-сессиями и прокси"
          action={
            <div className="flex gap-2">
              <Button variant="ghost" size="sm" onClick={() => setShowProxy(true)}>
                <Server size={14} /> Прокси
              </Button>
              <Button variant="ghost" size="sm" onClick={healthCheck} loading={checking}>
                <RefreshCw size={14} /> Проверить
              </Button>
              <Button size="sm" onClick={() => setShowImport(true)}>
                <Plus size={14} /> Импорт сессии
              </Button>
            </div>
          }
        />

        {/* Tabs */}
        <div className="flex gap-1 mb-6 bg-bg-2 p-1 rounded-xl w-fit border border-border">
          {(["accounts", "proxies"] as const).map(t => (
            <button key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-all ${
                tab === t ? "bg-accent text-white" : "text-text-muted hover:text-text"
              }`}
            >
              {t === "accounts" ? `Аккаунты (${accounts.length})` : `Прокси (${proxies.length})`}
            </button>
          ))}
        </div>

        {tab === "accounts" && (
          <Card>
            {loading ? (
              <div className="space-y-3">
                {[1,2,3].map(i => <div key={i} className="h-14 bg-surface-2 rounded-lg animate-pulse" />)}
              </div>
            ) : accounts.length === 0 ? (
              <EmptyState icon={UserCheck} title="Нет аккаунтов" subtitle="Импортируйте Telegram-сессию для начала работы" />
            ) : (
              <Table headers={["Аккаунт", "Телефон", "Статус", "Последний раз онлайн", ""]}>
                {accounts.map(acc => (
                  <tr key={acc.id} className="hover:bg-surface-hover/30 transition-colors">
                    <Td>
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-full bg-accent/15 flex items-center justify-center text-sm font-bold text-accent">
                          {(acc.first_name?.[0] || acc.phone?.[0] || "?").toUpperCase()}
                        </div>
                        <div>
                          <p className="font-medium text-text">{acc.first_name || "—"}</p>
                          {acc.username && <p className="text-xs text-text-muted">@{acc.username}</p>}
                        </div>
                      </div>
                    </Td>
                    <Td><span className="font-mono text-xs">{acc.phone}</span></Td>
                    <Td>
                      <div className="flex items-center gap-2">
                        {statusIcon(acc.status)}
                        <Badge variant={acc.status as any} label={acc.status} />
                      </div>
                    </Td>
                    <Td>
                      <span className="text-xs text-text-muted">
                        {acc.last_seen ? new Date(acc.last_seen).toLocaleString("ru-RU") : "—"}
                      </span>
                    </Td>
                    <Td>
                      <button onClick={() => deleteAccount(acc.id)} className="p-1.5 text-text-muted hover:text-red hover:bg-red-muted rounded-lg transition-all">
                        <Trash2 size={14} />
                      </button>
                    </Td>
                  </tr>
                ))}
              </Table>
            )}
          </Card>
        )}

        {tab === "proxies" && (
          <Card>
            {proxies.length === 0 ? (
              <EmptyState icon={Shield} title="Нет прокси" subtitle="Добавьте прокси для безопасной работы аккаунтов" />
            ) : (
              <Table headers={["Название", "Адрес", "Протокол", "Статус"]}>
                {proxies.map(p => (
                  <tr key={p.id} className="hover:bg-surface-hover/30 transition-colors">
                    <Td><span className="font-medium text-text">{p.label || "—"}</span></Td>
                    <Td><span className="font-mono text-xs">{p.host}:{p.port}</span></Td>
                    <Td><span className="text-xs uppercase text-accent font-medium">{p.protocol}</span></Td>
                    <Td><Badge variant="active" label="Активен" /></Td>
                  </tr>
                ))}
              </Table>
            )}
          </Card>
        )}
      </div>

      {showImport && <ImportModal proxies={proxies} onClose={() => setShowImport(false)} onSuccess={() => { setShowImport(false); load(); }} />}
      {showProxy  && <ProxyModal  onClose={() => setShowProxy(false)}  onSuccess={() => { setShowProxy(false);  load(); }} />}
    </DashboardLayout>
  );
}
