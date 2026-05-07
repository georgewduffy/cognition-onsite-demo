import { useCallback, useMemo, useState } from "react";
import type { RowSelectionState, Updater } from "@tanstack/react-table";

import { useAutoResolve } from "@/hooks/use-auto-resolve";
import { useVulnerabilities } from "@/hooks/use-vulnerabilities";
import { isIdentifiedIssue } from "@/lib/vulnerability-status";
import { VulnerabilitiesToolbar } from "./vulnerabilities-toolbar";
import { VulnerabilitiesTable } from "./vulnerabilities-table";

export function VulnerabilitiesPage() {
  const { issues, syncStatus, error, fixStatuses, sync, clear, startFix } =
    useVulnerabilities();
  const {
    enabled: autoResolveEnabled,
    pending: autoResolvePending,
    error: autoResolveError,
    setEnabled: setAutoResolveEnabled,
  } = useAutoResolve();

  // Selection is lifted up to the page so the primary Resolve button can
  // reflect the current identified vulnerability selection
  // count in its label. We clear selection whenever the user clicks the
  // trash button so the counter matches the (now-empty) table.
  const [rowSelection, setRowSelection] = useState<RowSelectionState>({});

  const handleRowSelectionChange = useCallback(
    (updater: Updater<RowSelectionState>) => {
      setRowSelection((prev) =>
        typeof updater === "function" ? updater(prev) : updater
      );
    },
    []
  );

  const handleClear = useCallback(() => {
    clear();
    setRowSelection({});
  }, [clear]);

  const selectedIdentifiedIds = useMemo(() => {
    const ids: number[] = [];
    for (const issue of issues) {
      if (
        rowSelection[String(issue.id)] &&
        isIdentifiedIssue(issue, fixStatuses)
      ) {
        ids.push(issue.id);
      }
    }
    return ids;
  }, [fixStatuses, issues, rowSelection]);

  const identifiedIds = useMemo(
    () =>
      issues
        .filter((issue) => isIdentifiedIssue(issue, fixStatuses))
        .map((issue) => issue.id),
    [fixStatuses, issues]
  );

  const hasSelectedRows = useMemo(
    () => issues.some((issue) => rowSelection[String(issue.id)]),
    [issues, rowSelection]
  );

  const targetIds = hasSelectedRows ? selectedIdentifiedIds : identifiedIds;
  const resolveLabel = hasSelectedRows
    ? `Resolve ${selectedIdentifiedIds.length} Vulnerabilit${
        selectedIdentifiedIds.length === 1 ? "y" : "ies"
      }`
    : "Resolve All";

  const handleResolveIssues = useCallback(() => {
    if (targetIds.length === 0) return;
    void startFix(targetIds);
  }, [startFix, targetIds]);

  const displayedError = error ?? autoResolveError;

  return (
    <div className="flex-1 overflow-auto">
      <div className="max-w-5xl mx-auto px-8 py-8">
        <div className="grid grid-cols-[minmax(0,1fr)_4rem] items-start gap-3">
          <VulnerabilitiesToolbar
            error={displayedError}
            autoResolveEnabled={autoResolveEnabled}
            autoResolvePending={autoResolvePending}
            onAutoResolveChange={(enabled) => void setAutoResolveEnabled(enabled)}
            canClear={issues.length > 0}
            onClear={handleClear}
            syncStatus={syncStatus}
            onSync={() => void sync()}
            resolveLabel={resolveLabel}
            canResolve={targetIds.length > 0}
            onResolve={handleResolveIssues}
          />
        </div>

        <div className="mt-5 h-px bg-border-secondary" />

        <div className="mt-6">
          <VulnerabilitiesTable
            issues={issues}
            fixStatuses={fixStatuses}
            onFix={startFix}
            rowSelection={rowSelection}
            onRowSelectionChange={handleRowSelectionChange}
          />
        </div>
      </div>
    </div>
  );
}
