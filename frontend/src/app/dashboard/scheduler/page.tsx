// src/app/dashboard/scheduler/page.tsx
"use client";
import { useState, useEffect } from "react";
import { Calendar, Plus, Clock, CheckCircle2, XCircle, Send } from "lucide-react";
import { automationApi, accountsApi, channelsApi } from "@/lib/api";
import { Card, Badge, Button, SectionHeader, Select, Input, EmptyState } from "@/components/ui";
import DashboardLayout from "@/components/dashboard/Layout";

function CreatePostModal({ accounts, channels, onClose, onSuccess }: {
  accounts: any[]; channels: any[]; onClose: () => void; onSuccess: () => void;
}) {
  const now = new Date();
  now.setMinutes(now.getMinutes() + 30);
  const defaultDt = now.toISOString().slice(0, 16);

  const [form, setForm] = useState({
    account_id: accounts[0]?.id || "",
    channel_id: channels[0]?.id || "",
    content: "",
    scheduled_at: defaultDt,
    enable_edit: false,
    auto_edit_offset: 3600,
    edit_content: "",
  });
  const [loading, setLoading] = useState(false);
  const set = (k: string) => (e: any) => setForm(f => ({ ...f, [k]: e.target.value }));

  async function submit() {
    if (!form.content.trim()) return;
    setLoading(true);
    const editAt = form.enable_edit
      ? new Date(new Date(form.scheduled_at).getTime() + form.auto_edit_offset * 1000).toISOString()
      : undefined;
    try {
      await automationApi.schedulePost({
        account_id: form.account_id,
        channel_id: form.channel_id,
        content: form.content,
        scheduled_at: new Date(form.scheduled_at).toISOString(),
        auto_edit_at: editAt,
        edit_content: form.enable_edit ? form.edit_content : undefined,
      });
      onSuccess();
    } finally { setLoading(false); }
  }

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-bg-2 border border-border rounded-2xl w-full max-w-lg animate-slide-up">
        <div className="p-6 border-b border-border flex items-center justify-between">
          <h2 className="font-display font-bold text-text">Запланировать пост</h2>
          <button onClick={onClose} className="text-text-muted hover:text-text">✕</button>
        </div>
        <div className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Select label="Аккаунт" value={form.account_id} onChange={set("account_id")}>
              {accounts.map(a => <option key={a.id} value={a.id}>{a.first_name || a.phone}</option>)}
            </Select>
            <Select label="Канал" value={form.channel_id} onChange={set("channel_id")}>
              {channels.map(c => <option key={c.id} value={c.id}>{c.title || c.username}</option>)}
            </Select>
          </div>

          <div>
            <label className="text-xs font-medium text-text-muted uppercase tracking-wider block mb-1.5">Текст поста *</label>
            <textarea
              rows={5}
              className="w-full bg-bg-3 border border-border rounded-lg px-3 py-2.5 text-sm text-text placeholder-text-dim focus:outline-none focus:border-accent transition-all resize-none"
              placeholder="Введите текст публикации..."
              value={form.content}
              onChange={e => setForm(f => ({ ...f, content: e.target.value }))}
            />
            <p className="text-xs text-text-dim mt-1 text-right">{form.content.length} символов</p>
          </div>

          <Input label="Дата и время публикации *" type="datetime-local" value={form.scheduled_at} onChange={set("scheduled_at")} />

          {/* Auto-edit toggle */}
          <div className="bg-bg-3 rounded-xl p-4 border border-border space-y-3">
            <label className="flex items-center justify-between cursor-pointer">
              <div>
                <p className="text-sm font-medium text-text">Авторедактирование</p>
                <p className="text-xs text-text-muted mt-0.5">Отредактировать пост через заданное время</p>
              </div>
              <div
                onClick={() => setForm(f => ({ ...f, enable_edit: !f.enable_edit }))}
                className={`w-10 h-5 rounded-full transition-all cursor-pointer relative ${form.enable_edit ? "bg-accent" : "bg-surface-2"}`}
              >
                <div className={`w-4 h-4 bg-white rounded-full absolute top-0.5 transition-all ${form.enable_edit ? "left-5" : "left-0.5"}`} />
              </div>
            </label>
            {form.enable_edit && (
              <>
                <div className="flex items-center gap-3">
                  <label className="text-sm text-text-muted whitespace-nowrap">Через (мин.)</label>
                  <input type="number" min="1" max="1440"
                    value={Math.round(form.auto_edit_offset / 60)}
                    onChange={e => setForm(f => ({ ...f, auto_edit_offset: parseInt(e.target.value) * 60 }))}
                    className="w-20 bg-bg border border-border rounded-lg px-2 py-1 text-sm text-text focus:outline-none focus:border-accent"
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-text-muted uppercase tracking-wider block mb-1.5">Новый текст (после редактирования)</label>
                  <textarea rows={3}
                    className="w-full bg-bg border border-border rounded-lg px-3 py-2 text-sm text-text placeholder-text-dim focus:outline-none focus:border-accent resize-none"
                    placeholder="Обновлённый текст..."
                    value={form.edit_content}
                    onChange={e => setForm(f => ({ ...f, edit_content: e.target.value }))}
                  />
                </div>
              </>
            )}
          </div>
        </div>
        <div className="p-6 pt-0 flex gap-3 justify-end">
          <Button variant="ghost" onClick={onClose}>Отмена</Button>
          <Button onClick={submit} loading={loading} disabled={!form.content.trim()}>
            <Send size={14} /> Запланировать
          </Button>
        </div>
      </div>
    </div>
  );
}

// Mock scheduled posts (in production — fetch from /scheduled-posts endpoint)
const MOCK_POSTS = [
  { id: "1", content: "📊 Новости рынка на сегодня...",  scheduled_at: new Date(Date.now() + 3600000).toISOString(),  status: "scheduled" },
  { id: "2", content: "🔥 Эксклюзивный материал...",     scheduled_at: new Date(Date.now() + 7200000).toISOString(),  status: "scheduled" },
  { id: "3", content: "📈 Обзор недели завершён.",        scheduled_at: new Date(Date.now() - 86400000).toISOString(), status: "posted" },
  { id: "4", content: "⚡ Срочное обновление...",         scheduled_at: new Date(Date.now() - 172800000).toISOString(),status: "failed" },
];

const STATUS_ICON: Record<string, React.ReactNode> = {
  scheduled: <Clock size={14} className="text-accent" />,
  posted:    <CheckCircle2 size={14} className="text-teal" />,
  failed:    <XCircle size={14} className="text-red" />,
};

export default function SchedulerPage() {
  const [accounts, setAccounts] = useState<any[]>([]);
  const [channels, setChannels] = useState<any[]>([]);
  const [showCreate, setShowCreate] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([accountsApi.list(), channelsApi.list()])
      .then(([a, c]) => {
        setAccounts(a.data.filter((x: any) => x.status === "active"));
        setChannels(c.data);
      })
      .finally(() => setLoading(false));
  }, []);

  const upcoming = MOCK_POSTS.filter(p => p.status === "scheduled");
  const history  = MOCK_POSTS.filter(p => p.status !== "scheduled");

  return (
    <DashboardLayout>
      <div className="p-8 animate-slide-up">
        <SectionHeader
          title="Планировщик"
          subtitle="Отложенные публикации и авторедактирование"
          action={
            <Button size="sm" onClick={() => setShowCreate(true)}
              disabled={accounts.length === 0 || channels.length === 0}
            >
              <Plus size={14} /> Запланировать пост
            </Button>
          }
        />

        <div className="grid grid-cols-3 gap-4 mb-6">
          {[
            { label: "Запланировано", value: upcoming.length,  color: "text-accent" },
            { label: "Опубликовано",  value: history.filter(p => p.status === "posted").length, color: "text-teal" },
            { label: "Ошибки",        value: history.filter(p => p.status === "failed").length, color: "text-red" },
          ].map(s => (
            <Card key={s.label}>
              <p className="text-xs text-text-muted mb-1">{s.label}</p>
              <p className={`text-2xl font-bold font-display ${s.color}`}>{s.value}</p>
            </Card>
          ))}
        </div>

        {/* Upcoming */}
        <div className="mb-6">
          <h2 className="text-sm font-semibold text-text mb-3 flex items-center gap-2">
            <Clock size={15} className="text-accent" /> Предстоящие публикации
          </h2>
          {upcoming.length === 0 ? (
            <Card><EmptyState icon={Calendar} title="Нет запланированных постов" /></Card>
          ) : (
            <div className="space-y-3">
              {upcoming.map(post => (
                <Card key={post.id} className="flex items-start gap-4">
                  <div className="flex-shrink-0 mt-0.5 w-8 h-8 rounded-lg bg-accent/10 flex items-center justify-center">
                    {STATUS_ICON[post.status]}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-text truncate">{post.content}</p>
                    <p className="text-xs text-text-muted mt-1">
                      {new Date(post.scheduled_at).toLocaleString("ru-RU", {
                        day: "2-digit", month: "long", hour: "2-digit", minute: "2-digit"
                      })}
                    </p>
                  </div>
                  <Badge variant="running" label="Ожидает" />
                </Card>
              ))}
            </div>
          )}
        </div>

        {/* History */}
        <div>
          <h2 className="text-sm font-semibold text-text mb-3 flex items-center gap-2">
            <CheckCircle2 size={15} className="text-teal" /> История публикаций
          </h2>
          <div className="space-y-2">
            {history.map(post => (
              <Card key={post.id} className="flex items-center gap-4 py-3">
                <div className="flex-shrink-0">
                  {STATUS_ICON[post.status]}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-text-muted truncate">{post.content}</p>
                  <p className="text-xs text-text-dim">
                    {new Date(post.scheduled_at).toLocaleString("ru-RU")}
                  </p>
                </div>
                <Badge
                  variant={post.status === "posted" ? "success" : "error"}
                  label={post.status === "posted" ? "Опубликовано" : "Ошибка"}
                />
              </Card>
            ))}
          </div>
        </div>
      </div>

      {showCreate && (
        <CreatePostModal
          accounts={accounts} channels={channels}
          onClose={() => setShowCreate(false)}
          onSuccess={() => { setShowCreate(false); }}
        />
      )}
    </DashboardLayout>
  );
}
