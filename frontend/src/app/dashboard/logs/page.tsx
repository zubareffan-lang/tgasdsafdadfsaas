"use client";

import { useState, useEffect } from "react";
import { 
  ClipboardList, 
  Clock, 
  User, 
  Zap, 
  AlertCircle, 
  CheckCircle2,
  ChevronDown,
  ChevronUp
} from "lucide-react";
import { automationApi } from "@/lib/api";
import { 
  Card, 
  Badge, 
  SectionHeader, 
  Table, 
  Td, 
  EmptyState, 
  Button 
} from "@/components/ui";
import DashboardLayout from "@/components/dashboard/Layout";
import { toast } from "react-hot-toast";

export default function LogsPage() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [mounted, setMounted] = useState(false);

  async function loadLogs() {
    setLoading(true);
    try {
      const response = await automationApi.getLogs();
      setLogs(response.data || []);
    } catch (error) {
      console.error("Ошибка загрузки логов:", error);
      toast.error("Не удалось загрузить логи");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    setMounted(true);
    loadLogs();
  }, []);

  if (!mounted) return null;

  const getEventIcon = (type: string, success: boolean) => {
    if (!success) return <AlertCircle size={14} className="text-red" />;
    const t = type?.toLowerCase() || "";
    if (t.includes('comment')) return <Zap size={14} className="text-accent" />;
    return <CheckCircle2 size={14} className="text-teal" />;
  };

  return (
    <DashboardLayout>
      <div className="p-8 animate-slide-up">
        <SectionHeader 
          title="Логи активности" 
          subtitle="Полная история действий системы без сокращений"
          action={
            <Button variant="ghost" size="sm" onClick={loadLogs} disabled={loading}>
              <Clock size={14} className={loading ? "animate-spin" : ""} /> Обновить
            </Button>
          }
        />

        <Card>
          {loading ? (
            <div className="space-y-4 p-4">
              {[1, 2, 3, 4, 5].map(i => (
                <div key={i} className="h-12 bg-surface-2 rounded-lg animate-pulse" />
              ))}
            </div>
          ) : logs.length === 0 ? (
            <EmptyState 
              icon={ClipboardList}
              title="Логи пусты"
              subtitle="Здесь появятся записи после запуска первых задач"
            />
          ) : (
            <Table headers={["Событие", "Аккаунт", "Статус", "Детали (Полные)", "Время"]}>
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-surface-hover/20 transition-colors border-b border-border/50">
                  <Td>
                    <div className="flex items-center gap-2">
                      {getEventIcon(log.event_type, log.success)}
                      <span className="font-medium text-text text-sm uppercase">
                        {(log.event_type || 'info').replace('_', ' ')}
                      </span>
                    </div>
                  </Td>
                  <Td>
                    <span className="text-xs text-text-muted font-mono">
                      {log.account_id || "Система"}
                    </span>
                  </Td>
                  <Td>
                    <Badge 
                      variant={log.success ? "success" : "error"} 
                      label={log.success ? "Успех" : "Ошибка"} 
                    />
                  </Td>
                  <Td>
                    <div className="py-2">
                      {/* Вывод ошибки, если она есть */}
                      {log.error_msg && (
                        <p className="text-sm text-red mb-1 font-medium">{log.error_msg}</p>
                      )}
                      
                      {/* Вывод всех деталей из JSON объекта без обрезки */}
                      <div className="text-sm text-text bg-bg-3 p-2 rounded border border-border/50 break-words max-w-xl">
                        {log.details ? (
                          <pre className="whitespace-pre-wrap font-sans text-xs">
                            {JSON.stringify(log.details, null, 2)}
                          </pre>
                        ) : (
                          <span className="text-text-muted italic">Нет дополнительных данных</span>
                        )}
                      </div>
                    </div>
                  </Td>
                  <Td>
                    <span className="text-xs text-text-muted whitespace-nowrap font-mono">
                      {log.created_at ? new Date(log.created_at).toLocaleString() : "---"}
                    </span>
                  </Td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      </div>
    </DashboardLayout>
  );
}