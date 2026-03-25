// src/app/dashboard/page.tsx
"use client";
import { useEffect, useState } from "react";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, BarChart, Bar
} from "recharts";
import { Users, Radio, Bot, ScrollText, Activity, TrendingUp, Clock, CheckCircle } from "lucide-react";
import { accountsApi, automationApi } from "@/lib/api";
import { StatCard, Card, Badge, SectionHeader } from "@/components/ui";
import DashboardLayout from "@/components/dashboard/Layout";

// Mock time-series data (replace with real API data)
const ACTIVITY_DATA = [
  { day: "Пн", comments: 12, reactions: 45, errors: 1 },
  { day: "Вт", comments: 18, reactions: 67, errors: 2 },
  { day: "Ср", comments: 24, reactions: 89, errors: 0 },
  { day: "Чт", comments: 15, reactions: 52, errors: 3 },
  { day: "Пт", comments: 30, reactions: 98, errors: 1 },
  { day: "Сб", comments: 22, reactions: 74, errors: 0 },
  { day: "Вс", comments: 8,  reactions: 31, errors: 0 },
];

const SCORE_DATA = [
  { name: "Канал A", score: 87 },
  { name: "Канал B", score: 72 },
  { name: "Канал C", score: 65 },
  { name: "Канал D", score: 91 },
  { name: "Канал E", score: 55 },
];

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-bg-3 border border-border rounded-xl p-3 shadow-xl text-xs">
      <p className="text-text-muted mb-2 font-medium">{label}</p>
      {payload.map((p: any) => (
        <p key={p.name} style={{ color: p.color }} className="flex gap-2">
          <span>{p.name}:</span><span className="font-bold">{p.value}</span>
        </p>
      ))}
    </div>
  );
};

export default function DashboardPage() {
  const [accounts, setAccounts]   = useState<any[]>([]);
  const [logs, setLogs]           = useState<any[]>([]);
  const [loading, setLoading]     = useState(true);

  useEffect(() => {
    Promise.all([
      accountsApi.list(),
      automationApi.getLogs(10),
    ]).then(([acc, lg]) => {
      setAccounts(acc.data);
      setLogs(lg.data);
    }).catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const activeCount = accounts.filter((a: any) => a.status === "active").length;

  return (
    <DashboardLayout>
      <div className="p-8 animate-slide-up">
        <SectionHeader
          title="Панель управления"
          subtitle={`Добро пожаловать · ${new Date().toLocaleDateString("ru-RU", { weekday: "long", day: "numeric", month: "long" })}`}
        />

        {/* ── Stats ── */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard label="Активных аккаунтов" value={loading ? "—" : activeCount}
            icon={Users} color="accent"
            trend={`Всего: ${accounts.length}`} />
          <StatCard label="Комментарии сегодня" value="47"
            icon={Activity} color="teal" trend="+12% вчера" />
          <StatCard label="Реакции сегодня"     value="183"
            icon={TrendingUp} color="amber" trend="+5% вчера" />
          <StatCard label="Задачи активны"      value="6"
            icon={Bot} color="accent" trend="3 канала" />
        </div>

        {/* ── Charts row ── */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-8">
          {/* Area chart */}
          <Card className="lg:col-span-2">
            <p className="text-sm font-semibold text-text mb-4 flex items-center gap-2">
              <Activity size={15} className="text-accent" />
              Активность за неделю
            </p>
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={ACTIVITY_DATA}>
                <defs>
                  <linearGradient id="gComments" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#4f72ff" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#4f72ff" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="gReactions" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#00d4b8" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#00d4b8" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#2a3150" />
                <XAxis dataKey="day" tick={{ fill: "#8892b0", fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: "#8892b0", fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip content={<CustomTooltip />} />
                <Area type="monotone" dataKey="comments"  name="Комментарии"
                  stroke="#4f72ff" fill="url(#gComments)"  strokeWidth={2} dot={false} />
                <Area type="monotone" dataKey="reactions" name="Реакции"
                  stroke="#00d4b8" fill="url(#gReactions)" strokeWidth={2} dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          </Card>

          {/* Bar chart */}
          <Card>
            <p className="text-sm font-semibold text-text mb-4 flex items-center gap-2">
              <TrendingUp size={15} className="text-teal" />
              AI-рейтинг каналов
            </p>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={SCORE_DATA} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#2a3150" horizontal={false} />
                <XAxis type="number" domain={[0, 100]} tick={{ fill: "#8892b0", fontSize: 10 }} axisLine={false} tickLine={false} />
                <YAxis type="category" dataKey="name" tick={{ fill: "#8892b0", fontSize: 10 }} axisLine={false} tickLine={false} width={60} />
                <Tooltip content={<CustomTooltip />} />
                <Bar dataKey="score" name="AI Score" fill="#4f72ff" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </div>

        {/* ── Account status + Recent logs ── */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Account status */}
          <Card>
            <p className="text-sm font-semibold text-text mb-4 flex items-center gap-2">
              <Users size={15} className="text-accent" />
              Статус аккаунтов
            </p>
            {loading ? (
              <div className="space-y-3">
                {[1,2,3].map(i => (
                  <div key={i} className="h-10 bg-surface-2 rounded-lg animate-pulse" />
                ))}
              </div>
            ) : accounts.length === 0 ? (
              <p className="text-text-muted text-sm text-center py-8">Нет аккаунтов. Добавьте первый.</p>
            ) : (
              <div className="space-y-2">
                {accounts.slice(0, 6).map((acc: any) => (
                  <div key={acc.id} className="flex items-center justify-between py-2 border-b border-border/50 last:border-0">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-accent/15 flex items-center justify-center text-xs font-bold text-accent">
                        {(acc.first_name?.[0] || acc.phone?.[0] || "?").toUpperCase()}
                      </div>
                      <div>
                        <p className="text-sm font-medium text-text">{acc.first_name || acc.phone}</p>
                        <p className="text-xs text-text-muted font-mono">{acc.phone}</p>
                      </div>
                    </div>
                    <Badge variant={acc.status as any} label={acc.status} />
                  </div>
                ))}
              </div>
            )}
          </Card>

          {/* Recent logs */}
          <Card>
            <p className="text-sm font-semibold text-text mb-4 flex items-center gap-2">
              <ScrollText size={15} className="text-accent" />
              Последние события
            </p>
            {loading ? (
              <div className="space-y-3">
                {[1,2,3].map(i => <div key={i} className="h-10 bg-surface-2 rounded-lg animate-pulse" />)}
              </div>
            ) : logs.length === 0 ? (
              <p className="text-text-muted text-sm text-center py-8">Активности пока нет</p>
            ) : (
              <div className="space-y-2">
                {logs.slice(0, 8).map((log: any) => (
                  <div key={log.id} className="flex items-start gap-3 py-2 border-b border-border/50 last:border-0">
                    <div className={`mt-0.5 flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center ${
                      log.success ? "bg-teal/15" : "bg-red-muted"
                    }`}>
                      {log.success
                        ? <CheckCircle size={12} className="text-teal" />
                        : <Clock size={12} className="text-red" />
                      }
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium text-text truncate">{log.event_type}</p>
                      <p className="text-xs text-text-muted">
                        {new Date(log.created_at).toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" })}
                      </p>
                    </div>
                    <Badge variant={log.success ? "success" : "error"} label={log.success ? "OK" : "Err"} />
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </DashboardLayout>
  );
}
