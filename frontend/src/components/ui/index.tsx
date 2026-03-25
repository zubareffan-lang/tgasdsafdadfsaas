// src/components/ui/index.tsx
import clsx from "clsx";
import { ReactNode } from "react";

// ─── Card ───────────────────────────────────────────────────
export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={clsx(
      "bg-surface rounded-xl border border-border p-5 animate-fade-in",
      className
    )}>
      {children}
    </div>
  );
}

// ─── Badge ──────────────────────────────────────────────────
const BADGE_VARIANTS = {
  active:    "bg-teal/15 text-teal border-teal/30",
  inactive:  "bg-surface-2 text-text-muted border-border",
  banned:    "bg-red-muted text-red border-red/30",
  flood_wait:"bg-amber-muted text-amber border-amber/30",
  running:   "bg-accent/15 text-accent border-accent/30",
  paused:    "bg-amber-muted text-amber border-amber/30",
  pending:   "bg-surface-2 text-text-muted border-border",
  error:     "bg-red-muted text-red border-red/30",
  success:   "bg-teal/15 text-teal border-teal/30",
};

export function Badge({ variant = "inactive", label }: { variant?: keyof typeof BADGE_VARIANTS; label: string }) {
  return (
    <span className={clsx(
      "inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-medium border",
      BADGE_VARIANTS[variant] ?? BADGE_VARIANTS.inactive
    )}>
      <span className={clsx(
        "w-1.5 h-1.5 rounded-full",
        variant === "active" || variant === "running" || variant === "success" ? "bg-current animate-pulse-slow" : "bg-current opacity-50"
      )} />
      {label}
    </span>
  );
}

// ─── Button ─────────────────────────────────────────────────
interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "ghost" | "danger";
  size?: "sm" | "md";
  loading?: boolean;
  children: ReactNode;
}

export function Button({ variant = "primary", size = "md", loading, children, className, ...props }: ButtonProps) {
  const base = "inline-flex items-center gap-2 font-medium rounded-lg transition-all duration-150 disabled:opacity-50 disabled:cursor-not-allowed";
  const variants = {
    primary: "bg-accent hover:bg-accent-hover text-white shadow-lg shadow-accent/20",
    ghost:   "bg-transparent hover:bg-surface-hover text-text-muted hover:text-text border border-border",
    danger:  "bg-red-muted hover:bg-red/20 text-red border border-red/30",
  };
  const sizes = { sm: "px-3 py-1.5 text-xs", md: "px-4 py-2 text-sm" };

  return (
    <button className={clsx(base, variants[variant], sizes[size], className)} disabled={loading} {...props}>
      {loading && (
        <svg className="animate-spin w-3.5 h-3.5" viewBox="0 0 24 24" fill="none">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.37 0 0 5.37 0 12h4z"/>
        </svg>
      )}
      {children}
    </button>
  );
}

// ─── Stat card ───────────────────────────────────────────────
export function StatCard({
  label, value, icon: Icon, trend, color = "accent"
}: {
  label: string; value: string | number;
  icon: React.ElementType; trend?: string;
  color?: "accent" | "teal" | "amber" | "red";
}) {
  const colors = {
    accent: "text-accent bg-accent/10",
    teal:   "text-teal bg-teal/10",
    amber:  "text-amber bg-amber/10",
    red:    "text-red bg-red/10",
  };
  return (
    <Card className="flex items-start justify-between">
      <div>
        <p className="text-text-muted text-xs font-medium uppercase tracking-wider mb-1">{label}</p>
        <p className="text-2xl font-bold text-text font-display">{value}</p>
        {trend && <p className="text-xs text-text-muted mt-1">{trend}</p>}
      </div>
      <div className={clsx("w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0", colors[color])}>
        <Icon size={20} />
      </div>
    </Card>
  );
}

// ─── Section header ──────────────────────────────────────────
export function SectionHeader({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return (
    <div className="flex items-start justify-between mb-6">
      <div>
        <h1 className="text-xl font-bold text-text font-display">{title}</h1>
        {subtitle && <p className="text-text-muted text-sm mt-0.5">{subtitle}</p>}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}

// ─── Input ───────────────────────────────────────────────────
export function Input({ label, error, className, ...props }: React.InputHTMLAttributes<HTMLInputElement> & { label?: string; error?: string }) {
  return (
    <div className="space-y-1.5">
      {label && <label className="text-xs font-medium text-text-muted uppercase tracking-wider">{label}</label>}
      <input
        className={clsx(
          "w-full bg-bg-3 border border-border rounded-lg px-3 py-2.5 text-sm text-text placeholder-text-dim",
          "focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all",
          error && "border-red",
          className
        )}
        {...props}
      />
      {error && <p className="text-xs text-red">{error}</p>}
    </div>
  );
}

// ─── Select ──────────────────────────────────────────────────
export function Select({ label, children, className, ...props }: React.SelectHTMLAttributes<HTMLSelectElement> & { label?: string }) {
  return (
    <div className="space-y-1.5">
      {label && <label className="text-xs font-medium text-text-muted uppercase tracking-wider">{label}</label>}
      <select
        className={clsx(
          "w-full bg-bg-3 border border-border rounded-lg px-3 py-2.5 text-sm text-text",
          "focus:outline-none focus:border-accent transition-all appearance-none",
          className
        )}
        {...props}
      >
        {children}
      </select>
    </div>
  );
}

// ─── Empty state ─────────────────────────────────────────────
export function EmptyState({ icon: Icon, title, subtitle }: { icon: React.ElementType; title: string; subtitle?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <div className="w-14 h-14 rounded-2xl bg-surface flex items-center justify-center mb-4 border border-border">
        <Icon size={24} className="text-text-muted" />
      </div>
      <p className="text-text font-medium">{title}</p>
      {subtitle && <p className="text-text-muted text-sm mt-1">{subtitle}</p>}
    </div>
  );
}

// ─── Table ───────────────────────────────────────────────────
export function Table({ headers, children }: { headers: string[]; children: ReactNode }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border">
            {headers.map((h) => (
              <th key={h} className="text-left text-xs font-medium text-text-muted uppercase tracking-wider py-3 px-4 first:pl-0 last:pr-0">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border/50">{children}</tbody>
      </table>
    </div>
  );
}

export function Td({ children, className }: { children: ReactNode; className?: string }) {
  return <td className={clsx("py-3 px-4 text-text first:pl-0 last:pr-0", className)}>{children}</td>;
}
