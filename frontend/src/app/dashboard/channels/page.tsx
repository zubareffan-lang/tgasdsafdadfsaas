// src/app/dashboard/channels/page.tsx
"use client";
import { useState, useEffect } from "react";
import { Search, Radio, Plus, BarChart2, Eye, Users2, Zap } from "lucide-react";
import { channelsApi, accountsApi } from "@/lib/api";
import { Card, Badge, Button, SectionHeader, Input, Select, EmptyState, Table, Td } from "@/components/ui";
import DashboardLayout from "@/components/dashboard/Layout";

type Channel = {
  id: string; username: string; title: string;
  member_count: number; engagement_rate: number;
  ai_score: number; is_monitored: boolean;
};

function ScoreBar({ score }: { score: number }) {
  const color = score >= 75 ? "bg-teal" : score >= 50 ? "bg-accent" : "bg-amber";
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1.5 bg-bg-3 rounded-full overflow-hidden w-20">
        <div className={`h-full ${color} rounded-full transition-all duration-700`} style={{ width: `${score}%` }} />
      </div>
      <span className="text-xs font-bold text-text w-8 text-right">{score?.toFixed(0)}</span>
    </div>
  );
}

export default function ChannelsPage() {
  const [channels, setChannels]     = useState<Channel[]>([]);
  const [accounts, setAccounts]     = useState<any[]>([]);
  const [loading, setLoading]       = useState(true);
  const [analyzing, setAnalyzing]   = useState(false);
  const [searching, setSearching]   = useState(false);
  const [searchResults, setResults] = useState<any[]>([]);

  const [selectedAccount, setSelectedAccount] = useState("");
  const [analyzeInput, setAnalyzeInput]       = useState("");
  const [searchQuery, setSearchQuery]         = useState("");
  const [tab, setTab] = useState<"my" | "search">("my");

  async function load() {
    setLoading(true);
    try {
      const [ch, acc] = await Promise.all([channelsApi.list(), accountsApi.list()]);
      setChannels(ch.data);
      setAccounts(acc.data.filter((a: any) => a.status === "active"));
      if (acc.data.length > 0) setSelectedAccount(acc.data[0].id);
    } finally { setLoading(false); }
  }

  useEffect(() => { load(); }, []);

  async function analyze() {
    if (!selectedAccount || !analyzeInput) return;
    setAnalyzing(true);
    try {
      await channelsApi.analyze({ account_id: selectedAccount, channel_username: analyzeInput });
      setAnalyzeInput("");
      await load();
    } finally { setAnalyzing(false); }
  }

  async function search() {
    if (!selectedAccount || !searchQuery) return;
    setSearching(true);
    try {
      const res = await channelsApi.search({ account_id: selectedAccount, query: searchQuery, limit: 15 });
      setResults(res.data);
    } finally { setSearching(false); }
  }

  return (
    <DashboardLayout>
      <div className="p-8 animate-slide-up">
        <SectionHeader title="Каналы" subtitle="Поиск, анализ и мониторинг Telegram-каналов" />

        {/* Controls */}
        <Card className="mb-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
            <Select
              label="Аккаунт для запросов"
              value={selectedAccount}
              onChange={e => setSelectedAccount(e.target.value)}
            >
              {accounts.length === 0 && <option value="">Нет активных аккаунтов</option>}
              {accounts.map(a => (
                <option key={a.id} value={a.id}>
                  {a.first_name || a.phone} ({a.status})
                </option>
              ))}
            </Select>
            <Input
              label="Анализ канала (username или ссылка)"
              placeholder="@channel или https://t.me/..."
              value={analyzeInput}
              onChange={e => setAnalyzeInput(e.target.value)}
              onKeyDown={e => e.key === "Enter" && analyze()}
            />
            <Button onClick={analyze} loading={analyzing} disabled={!selectedAccount || !analyzeInput}>
              <BarChart2 size={14} /> Анализировать
            </Button>
          </div>
        </Card>

        {/* Tabs */}
        <div className="flex gap-1 mb-6 bg-bg-2 p-1 rounded-xl w-fit border border-border">
          {(["my", "search"] as const).map(t => (
            <button key={t} onClick={() => setTab(t)}
              className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-all ${
                tab === t ? "bg-accent text-white" : "text-text-muted hover:text-text"
              }`}
            >
              {t === "my" ? `Мои каналы (${channels.length})` : "Поиск каналов"}
            </button>
          ))}
        </div>

        {/* My channels */}
        {tab === "my" && (
          <Card>
            {loading ? (
              <div className="space-y-3">{[1,2,3].map(i => <div key={i} className="h-14 bg-surface-2 rounded-lg animate-pulse" />)}</div>
            ) : channels.length === 0 ? (
              <EmptyState icon={Radio} title="Нет каналов" subtitle="Проанализируйте канал чтобы добавить его в список" />
            ) : (
              <Table headers={["Канал", "Подписчики", "Вовлечённость", "AI Score", "Мониторинг"]}>
                {channels.map(ch => (
                  <tr key={ch.id} className="hover:bg-surface-hover/30 transition-colors">
                    <Td>
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-xl bg-teal/10 flex items-center justify-center">
                          <Radio size={16} className="text-teal" />
                        </div>
                        <div>
                          <p className="font-medium text-text">{ch.title}</p>
                          <p className="text-xs text-text-muted">@{ch.username}</p>
                        </div>
                      </div>
                    </Td>
                    <Td>
                      <div className="flex items-center gap-1.5">
                        <Users2 size={13} className="text-text-muted" />
                        <span className="text-sm">{ch.member_count?.toLocaleString("ru-RU") || "—"}</span>
                      </div>
                    </Td>
                    <Td>
                      <div className="flex items-center gap-1.5">
                        <Eye size={13} className="text-text-muted" />
                        <span className="text-sm">{ch.engagement_rate?.toFixed(1) || "—"}%</span>
                      </div>
                    </Td>
                    <Td>
                      {ch.ai_score != null
                        ? <ScoreBar score={ch.ai_score} />
                        : <span className="text-text-muted text-xs">—</span>
                      }
                    </Td>
                    <Td>
                      <Badge variant={ch.is_monitored ? "active" : "inactive"} label={ch.is_monitored ? "Активен" : "Выключен"} />
                    </Td>
                  </tr>
                ))}
              </Table>
            )}
          </Card>
        )}

        {/* Search tab */}
        {tab === "search" && (
          <>
            <div className="flex gap-3 mb-4">
              <Input
                className="flex-1"
                placeholder="Введите ключевое слово для поиска..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                onKeyDown={e => e.key === "Enter" && search()}
              />
              <Button onClick={search} loading={searching} disabled={!selectedAccount || !searchQuery}>
                <Search size={14} /> Поиск
              </Button>
            </div>
            <Card>
              {searchResults.length === 0 ? (
                <EmptyState icon={Search} title="Введите запрос для поиска" subtitle="Найдите каналы по ключевым словам" />
              ) : (
                <Table headers={["Канал", "Подписчики", ""]}>
                  {searchResults.map((r, i) => (
                    <tr key={i} className="hover:bg-surface-hover/30 transition-colors">
                      <Td>
                        <div className="flex items-center gap-3">
                          <div className="w-9 h-9 rounded-xl bg-accent/10 flex items-center justify-center">
                            <Radio size={16} className="text-accent" />
                          </div>
                          <div>
                            <p className="font-medium text-text">{r.title}</p>
                            {r.username && <p className="text-xs text-text-muted">@{r.username}</p>}
                          </div>
                        </div>
                      </Td>
                      <Td><span className="text-sm">{r.members?.toLocaleString("ru-RU") || "—"}</span></Td>
                      <Td>
                        <Button size="sm" variant="ghost"
                          onClick={() => { setAnalyzeInput(r.username || ""); setTab("my"); }}
                        >
                          <Zap size={12} /> Анализ
                        </Button>
                      </Td>
                    </tr>
                  ))}
                </Table>
              )}
            </Card>
          </>
        )}
      </div>
    </DashboardLayout>
  );
}
