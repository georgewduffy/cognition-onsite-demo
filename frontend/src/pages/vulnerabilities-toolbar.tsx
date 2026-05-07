import { RefreshCwIcon, Trash2Icon } from "lucide-react";

import { Toggle } from "@/components/ui/toggle";
import type { SyncStatus } from "@/hooks/use-vulnerabilities";

interface VulnerabilitiesToolbarProps {
  error: string | null;
  autoResolveEnabled: boolean;
  autoResolvePending: boolean;
  onAutoResolveChange: (enabled: boolean) => void;
  canClear: boolean;
  onClear: () => void;
  syncStatus: SyncStatus;
  onSync: () => void;
  resolveLabel: string;
  canResolve: boolean;
  onResolve: () => void;
}

export function VulnerabilitiesToolbar({
  error,
  autoResolveEnabled,
  autoResolvePending,
  onAutoResolveChange,
  canClear,
  onClear,
  syncStatus,
  onSync,
  resolveLabel,
  canResolve,
  onResolve,
}: VulnerabilitiesToolbarProps) {
  const syncClassName =
    "inline-flex h-8 w-8 items-center justify-center rounded-md border border-border-primary bg-transparent text-text-secondary transition-colors hover:text-text-primary hover:bg-hover-fill disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer " +
    (syncStatus === "success"
      ? "text-brand-green hover:text-brand-green border-brand-green/40"
      : "");

  return (
    <div className="flex items-start justify-between gap-4">
      <div className="min-w-0">
        <h1 className="text-[22px] font-semibold text-text-primary">
          Vulnerabilities
        </h1>
        <p className="mt-1 text-[13px] text-text-secondary">
          Vulnerabilities reported as issues in the connected GitHub codebase.
        </p>
      </div>
      <div className="flex items-center gap-2 pt-1">
        {error && (
          <span className="text-destructive font-medium text-[12px]">
            Error: {error}
          </span>
        )}
        <Toggle
          pressed={autoResolveEnabled}
          onPressedChange={(pressed) => onAutoResolveChange(pressed)}
          disabled={autoResolvePending}
          title={
            autoResolveEnabled
              ? "Auto-resolve new vulnerabilities"
              : "Manual resolve mode"
          }
          aria-label="Toggle auto-resolve"
        >
          Auto
        </Toggle>
        <button
          type="button"
          onClick={onClear}
          disabled={!canClear}
          title="Clear vulnerabilities"
          aria-label="Clear vulnerabilities"
          className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-border-primary bg-transparent text-text-secondary transition-colors hover:text-text-primary hover:bg-hover-fill disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
        >
          <Trash2Icon className="size-4" aria-hidden />
        </button>
        <button
          type="button"
          onClick={onSync}
          disabled={syncStatus === "loading"}
          title={syncStatus === "success" ? "Synced" : "Sync vulnerability issues"}
          aria-label="Sync vulnerability issues"
          className={syncClassName}
        >
          <RefreshCwIcon
            className={
              "size-4 " + (syncStatus === "loading" ? "animate-spin" : "")
            }
            aria-hidden
          />
        </button>
        <button
          type="button"
          onClick={onResolve}
          disabled={!canResolve}
          className="inline-flex h-8 items-center justify-center rounded-md bg-brand-blue px-3 text-[13px] font-medium text-white transition-colors hover:bg-brand-blue/90 disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
        >
          {resolveLabel}
        </button>
      </div>
    </div>
  );
}
