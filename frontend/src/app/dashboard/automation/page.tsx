// src/app/dashboard/automation/page.tsx
"use client";
import { useState, useEffect } from "react";
import { Bot, Play, Pause, Plus, MessageSquare, Heart, Smile } from "lucide-react";
import { automationApi, accountsApi, channelsApi } from "@/lib/api";
import { Card, Badge, Button, SectionHeader, Select, EmptyState, Table, Td } from "@/components/ui";
import DashboardLayout from "@/components/dashboard/Layout";
import { toast } from "react-hot-toast";

type Task = {
  id: string; task_type: string; status: string;
  persona: string; run_count: number; account_id: string;
};

const PERSONAS = [
  { value: "expert",      label: "🎓 Эксперт",      desc: "Авторитетно, с фактами" },
  { value: "friendly",    label: "😊 Дружелюбный",   desc: "Тепло, с живостью" },
  { value: "informative", label: "📊 Информативный",  desc: "Структурированно, дополняет" },
];

const TASK_TYPES = [
  { value: "comment",  label: "💬 Автокомментарии", icon: MessageSquare },
  { value: "reaction", label: "❤️ Автореакции",     icon: Heart },
  { value: "watch",    label: "👁 Мониторинг",       icon: Smile },
];

function CreateTaskModal({ accounts, channels, onClose, onSuccess }: {
  accounts: any[]; channels: any[]; onClose: () => void; onSuccess: () => void;
}) {
  const [form, setForm] = useState({
    account_id: accounts[0]?.id || "",
    channel_id: channels[0]?.id || "",
    task_type: "comment",
    persona: "friendly",
    auto_comment: true,
    auto_react: true,
    edit_after_seconds: 0,
  });
  const [loading, setLoading] = useState(false);
  const set = (k: string) => (e: any) => setForm(f => ({ ...f, [k]: e.target.value }));

  async function submit() {
    if (!form.account_id || !form.channel_id) {
        toast.error("Выберите аккаунт и канал");
        return;
    }
    setLoading(true);
    try {
      await automationApi.createTask({
        account_id: form.account_id,
        channel_id: form.channel_id,
        task_type: form.task_type,
        persona: form.persona,
        config: {
          auto_comment: form.auto_comment,
          auto_react: form.auto_react,
          edit_after_seconds: form.edit_after_seconds || undefined,
        },
      });
      toast.success("Задача создана");
      onSuccess();
    } catch (e) {
      toast.error("Ошибка при создании задачи");
    } finally { setLoading(false); }
  }

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-bg-2 border border-border rounded-2xl w-full max-w-lg animate-slide-up">
        <div className="p-6 border-b border-border flex items-center justify-between">
          <h2 className="font-display font-bold text-text">Новая задача</h2>
          <button onClick={onClose} className="text-text-muted hover:text-text">✕</button>
        </div>
        <div className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Select suppressHydrationWarning label="Аккаунт" value={form.account_id} onChange={set("account_id")}>
              {accounts.map(a => <option key={a.id} value={a.id}>{a.first_name || a.phone}</option>)}
            </Select>
            <Select suppressHydrationWarning label="Канал" value={form.channel_id} onChange={set("channel_id")}>
              {channels.map(c => <option key={c.id} value={c.id}>{c.title || c.username}</option>)}
            </Select>
          </div>

          <div>
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-2">Тип задачи</p>
            <div className="grid grid-cols-3 gap-2">
              {TASK_TYPES.map(t => (
                <button key={t.value} onClick={() => setForm(f => ({ ...f, task_type: t.value }))}
                  className={`p-3 rounded-xl border text-xs font-medium text-center transition-all ${
                    form.task_type === t.value
                      ? "border-accent bg-accent/10 text-accent"
                      : "border-border bg-surface text-text-muted hover:border-border-bright"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider mb-2">Персона AI</p>
            <div className="space-y-2">
              {PERSONAS.map(p => (
                <label key={p.value}
                  className={`flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-all ${
                    form.persona === p.value
                      ? "border-accent bg-accent/10"
                      : "border-border bg-surface hover:border-border-bright"
                  }`}
                >
                  <input type="radio" name="persona" value={p.value}
                    checked={form.persona === p.value}
                    onChange={set("persona")}
                    className="accent-accent"
                  />
                  <div>
                    <p className="text-sm font-medium text-text">{p.label}</p>
                    <p className="text-xs text-text-muted">{p.desc}</p>
                  </div>
                </label>
              ))}
            </div>
          </div>

          <div className="bg-bg-3 rounded-xl p-4 space-y-3 border border-border">
            <p className="text-xs font-medium text-text-muted uppercase tracking-wider">Параметры</p>
            <label className="flex items-center justify-between">
              <span className="text-sm text-text">Автокомментарии</span>
              <input type="checkbox" checked={form.auto_comment}
                onChange={e => setForm(f => ({ ...f, auto_comment: e.target.checked }))}
                className="w-4 h-4 accent-accent"
              />
            </label>
            <label className="flex items-center justify-between">
              <span className="text-sm text-text">Автореакции</span>
              <input type="checkbox" checked={form.auto_react}
                onChange={e => setForm(f => ({ ...f, auto_react: e.target.checked }))}
                className="w-4 h-4 accent-accent"
              />
            </label>
            <div className="flex items-center justify-between gap-4">
              <span className="text-sm text-text flex-1">Авторедактирование через (сек.)</span>
              <input type="number" min="0" max="3600" placeholder="0"
                value={form.edit_after_seconds || ""}
                onChange={e => setForm(f => ({ ...f, edit_after_seconds: parseInt(e.target.value) || 0 }))}
                className="w-20 bg-bg border border-border rounded-lg px-2 py-1 text-sm text-text focus:outline-none focus:border-accent"
              />
            </div>
          </div>
        </div>
        <div className="p-6 pt-0 flex gap-3 justify-end">
          <Button variant="ghost" onClick={onClose}>Отмена</Button>
          <Button onClick={submit} loading={loading}>Создать задачу</Button>
        </div>
      </div>
    </div>
  );
}

export default function AutomationPage() {
  const [tasks, setTasks]       = useState<Task[]>([]);
  const [accounts, setAccounts] = useState<any[]>([]);
  const [channels, setChannels] = useState<any[]>([]);
  const [loading, setLoading]   = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [mounted, setMounted] = useState(false);

  async function load() {
    setLoading(true);
    try {
      // Ключевое изменение: allSettled предотвращает падение всей страницы
      const results = await Promise.allSettled([
        automationApi.listTasks(),
        accountsApi.list(),
        channelsApi.list(),
      ]);

      if (results[0].status === "fulfilled") {
        setTasks(results[0].value.data);
      } else {
        console.error("Ошибка загрузки задач:", results[0].reason);
      }

      if (results[1].status === "fulfilled") {
        setAccounts(results[1].value.data.filter((x: any) => x.status === "active" || x.status === "online"));
      }

      if (results[2].status === "fulfilled") {
        setChannels(results[2].value.data);
      }
    } catch (e) {
        toast.error("Ошибка сети при загрузке данных");
    } finally { setLoading(false); }
  }

  useEffect(() => {
    setMounted(true);
    load();
  }, []);

  async function toggleStatus(task: Task) {
    try {
        const next = task.status === "running" ? "paused" : "running";
        await automationApi.updateTaskStatus(task.id, next);
        setTasks(ts => ts.map(t => t.id === task.id ? { ...t, status: next } : t));
        toast.success(`Задача ${next === 'running' ? 'запущена' : 'на паузе'}`);
    } catch (e) {
        toast.error("Не удалось изменить статус");
    }
  }

  const typeIcon = (type: string) => {
    if (type === "comment")  return <MessageSquare size={14} className="text-accent" />;
    if (type === "reaction") return <Heart size={14} className="text-red" />;
    return <Bot size={14} className="text-teal" />;
  };

  if (!mounted) return null;

  return (
    <DashboardLayout>
      <div className="p-8 animate-slide-up">
        <SectionHeader
          title="Автоматизация"
          subtitle="Задачи взаимодействия с контентом каналов"
          action={
            <Button size="sm" onClick={() => setShowCreate(true)}
              disabled={accounts.length === 0 || channels.length === 0}
            >
              <Plus size={14} /> Создать задачу
            </Button>
          }
        />

        {(accounts.length === 0 || channels.length === 0) && !loading && (
          <div suppressHydrationWarning className="mb-6 p-4 bg-amber-muted border border-amber/30 rounded-xl text-sm text-amber flex items-center gap-2">
            <Bot size={16} />
            {accounts.length === 0
              ? "Добавьте активный аккаунт для создания задач"
              : "Проанализируйте хотя бы один канал для создания задач"
            }
          </div>
        )}

        <div className="grid grid-cols-3 gap-4 mb-6">
          {[
            { label: "Всего задач", value: tasks.length, color: "text-text" },
            { label: "Активных",   value: tasks.filter(t => t.status === "running").length, color: "text-teal" },
            { label: "На паузе",   value: tasks.filter(t => t.status === "paused").length,  color: "text-amber" },
          ].map(s => (
            <Card key={s.label} className="flex items-center gap-4">
              <div suppressHydrationWarning>
                <p className="text-xs text-text-muted mb-1">{s.label}</p>
                <p className={`text-2xl font-bold font-display ${s.color}`}>{s.value}</p>
              </div>
            </Card>
          ))}
        </div>

        <Card>
          {loading ? (
            <div className="space-y-3">{[1,2,3].map(i => <div key={i} className="h-14 bg-surface-2 rounded-lg animate-pulse" />)}</div>
          ) : tasks.length === 0 ? (
            <EmptyState icon={Bot} title="Нет задач" subtitle="Создайте задачу для автоматизации работы с каналами" />
          ) : (
            <Table headers={["Тип", "Персона", "Запусков", "Статус", "Управление"]}>
              {tasks.map(task => (
                <tr key={task.id} className="hover:bg-surface-hover/30 transition-colors">
                  <Td>
                    <div className="flex items-center gap-2">
                      {typeIcon(task.task_type)}
                      <span className="font-medium text-text capitalize">{task.task_type}</span>
                    </div>
                  </Td>
                  <Td>
                    <span className="text-sm text-text-muted capitalize">
                      {PERSONAS.find(p => p.value === task.persona)?.label || task.persona}
                    </span>
                  </Td>
                  <Td>
                    <span suppressHydrationWarning className="font-mono text-sm text-text-muted">{(task as any).run_count || 0}</span>
                  </Td>
                  <Td suppressHydrationWarning><Badge variant={task.status as any} label={task.status} /></Td>
                  <Td>
                    <Button suppressHydrationWarning size="sm" variant="ghost" onClick={() => toggleStatus(task)}>
                      {task.status === "running"
                        ? <><Pause size={12} /> Пауза</>
                        : <><Play size={12} />  Запуск</>
                      }
                    </Button>
                  </Td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      </div>

      {showCreate && (
        <CreateTaskModal
          accounts={accounts} channels={channels}
          onClose={() => setShowCreate(false)}
          onSuccess={() => { setShowCreate(false); load(); }}
        />
      )}
    </DashboardLayout>
  );
}