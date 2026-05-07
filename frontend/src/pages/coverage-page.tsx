import { useCallback, useMemo, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import {
  BarChart3Icon,
  BookOpenIcon,
  BrainCircuitIcon,
  CheckCircle2Icon,
  ChevronDownIcon,
  ChevronRightIcon,
  ClipboardListIcon,
  GitPullRequestIcon,
  LoaderIcon,
  PencilIcon,
  PlusIcon,
  RefreshCwIcon,
  SaveIcon,
  ShieldCheckIcon,
  SparklesIcon,
  XIcon,
} from "lucide-react";

import {
  DevinActionState,
  type ComplianceGap,
  type DevinPlaybook,
  type FixIssueStatus,
  type LocalCoverageMetrics,
  type PlaybookPayload,
  type SessionInsightsResponse,
} from "@/api/client";
import { useCoverageDemo } from "@/hooks/use-coverage-demo";
import {
  getEffectiveCoverageStatus,
  isAssignableCoverageGap,
} from "@/lib/coverage-status";

const COVERAGE_STANDARDS = [
  { label: "Transaction Processing", tag: "transaction-processing" },
  { label: "Authentication", tag: "authentication" },
  { label: "PII Handling", tag: "pii-handling" },
  { label: "Audit Logging", tag: "audit-logging" },
] as const;

function formatAcus(value: number | null | undefined) {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return "0";
  }
  if (value > 0 && value < 0.01) return "<0.01";
  if (value < 10) return value.toFixed(2);
  if (value < 100) return value.toFixed(1);
  return String(Math.round(value));
}

function statusLabel(status: FixIssueStatus | undefined) {
  const state = status?.state ?? DevinActionState.NOT_FIXED;
  switch (state) {
    case DevinActionState.NOT_FIXED:
      return "Gap Identified";
    case DevinActionState.REQUEST_SENT:
      return "Waking Devin up";
    case DevinActionState.FIXING:
      return "Writing tests";
    case DevinActionState.FIXED:
      return "PR Ready";
    case DevinActionState.RESOLVED:
      return "Resolved";
  }
}

function statusClassName(status: FixIssueStatus | undefined) {
  const state = status?.state ?? DevinActionState.NOT_FIXED;
  if (state === DevinActionState.FIXED) {
    return "bg-brand-purple/15 text-brand-purple";
  }
  if (state === DevinActionState.RESOLVED) {
    return "bg-brand-green/15 text-brand-green";
  }
  if (state === DevinActionState.REQUEST_SENT || state === DevinActionState.FIXING) {
    return "bg-brand-blue/15 text-brand-blue";
  }
  return "bg-red-500/15 text-red-400";
}

function StatusBadge({ status }: { status: FixIssueStatus | undefined }) {
  const state = status?.state ?? DevinActionState.NOT_FIXED;
  const loading =
    state === DevinActionState.REQUEST_SENT || state === DevinActionState.FIXING;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-[12px] font-medium ${statusClassName(status)}`}
    >
      {loading ? (
        <LoaderIcon className="size-3 animate-spin" aria-hidden />
      ) : (
        <span aria-hidden className="size-1.5 rounded-full bg-current" />
      )}
      {statusLabel(status)}
    </span>
  );
}

function SummaryStrip({
  metrics,
}: {
  metrics: LocalCoverageMetrics | undefined;
}) {
  const cards = [
    {
      label: "OCC Readiness",
      value: metrics && metrics.open_gaps === 0 ? "Ready" : "At Risk",
      icon: ShieldCheckIcon,
    },
    {
      label: "Critical Gaps",
      value: metrics?.open_gaps ?? 0,
      icon: ClipboardListIcon,
    },
    {
      label: "Devin Sessions",
      value: metrics?.sessions_started ?? 0,
      icon: BrainCircuitIcon,
    },
    {
      label: "PRs Ready",
      value: metrics?.prs_ready ?? 0,
      icon: GitPullRequestIcon,
    },
    {
      label: "ACUs Used",
      value: formatAcus(metrics?.acus_consumed),
      icon: BarChart3Icon,
    },
  ];

  return (
    <div className="grid grid-cols-5 gap-3">
      {cards.map((card) => (
        <div
          key={card.label}
          className="rounded-lg border border-border-primary bg-elevated px-3 py-3"
        >
          <div className="flex items-center gap-2 text-[12px] text-text-secondary">
            <card.icon className="size-3.5" aria-hidden />
            <span>{card.label}</span>
          </div>
          <div className="mt-2 text-[22px] font-semibold text-text-primary">
            {card.value}
          </div>
        </div>
      ))}
    </div>
  );
}

function ActionButton({
  children,
  onClick,
  disabled,
  variant = "primary",
}: {
  children: ReactNode;
  onClick: () => void;
  disabled?: boolean;
  variant?: "primary" | "secondary";
}) {
  const className =
    variant === "primary"
      ? "bg-brand-blue text-white hover:bg-brand-blue/90"
      : "border border-border-primary bg-transparent text-text-secondary hover:text-text-primary hover:bg-hover-fill";
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`inline-flex h-8 items-center justify-center gap-1.5 rounded-md px-3 text-[13px] font-medium transition-colors disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer ${className}`}
    >
      {children}
    </button>
  );
}

function CoverageToolbar({
  error,
  seedStatus,
  syncStatus,
  assignableCount,
  onSeed,
  onSync,
  onAssignAll,
}: {
  error: string | null;
  seedStatus: string;
  syncStatus: string;
  assignableCount: number;
  onSeed: () => void;
  onSync: () => void;
  onAssignAll: () => void;
}) {
  return (
    <div className="flex items-start justify-between gap-4">
      <div className="min-w-0">
        <h1 className="text-[22px] font-semibold text-text-primary">
          Compliance Coverage
        </h1>
        <p className="mt-1 text-[13px] text-text-secondary">
          BofA OCC-readiness gaps in the connected Superset repository.
        </p>
      </div>
      <div className="flex flex-wrap items-center justify-end gap-2 pt-1">
        {error && (
          <span className="max-w-[360px] truncate text-[12px] font-medium text-destructive">
            Error: {error}
          </span>
        )}
        <ActionButton
          variant="secondary"
          onClick={onSeed}
          disabled={seedStatus === "loading"}
        >
          {seedStatus === "loading" ? (
            <LoaderIcon className="size-3.5 animate-spin" aria-hidden />
          ) : (
            <SparklesIcon className="size-3.5" aria-hidden />
          )}
          Seed Demo Gaps
        </ActionButton>
        <ActionButton
          variant="secondary"
          onClick={onSync}
          disabled={syncStatus === "loading"}
        >
          <RefreshCwIcon
            className={
              "size-3.5 " + (syncStatus === "loading" ? "animate-spin" : "")
            }
            aria-hidden
          />
          Sync
        </ActionButton>
        <ActionButton onClick={onAssignAll} disabled={assignableCount === 0}>
          Assign All
        </ActionButton>
      </div>
    </div>
  );
}

function CoverageTable({
  gaps,
  fixStatuses,
  insights,
  insightLoadingBySession,
  onAssign,
  onGenerateInsights,
}: {
  gaps: ComplianceGap[];
  fixStatuses: Record<number, FixIssueStatus>;
  insights: Record<string, SessionInsightsResponse>;
  insightLoadingBySession: Record<string, boolean>;
  onAssign: (gapId: number) => void;
  onGenerateInsights: (sessionId: string) => void;
}) {
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});

  const gapsByStandard = useMemo(() => {
    const grouped: Record<string, ComplianceGap[]> = {};
    for (const standard of COVERAGE_STANDARDS) {
      grouped[standard.tag] = [];
    }
    for (const gap of gaps) {
      const key = grouped[gap.coverage_standard_label]
        ? gap.coverage_standard_label
        : "transaction-processing";
      grouped[key].push(gap);
    }
    return grouped;
  }, [gaps]);

  return (
    <div className="overflow-hidden rounded-lg border border-border-primary bg-elevated">
      {COVERAGE_STANDARDS.map((standard) => {
        const standardGaps = gapsByStandard[standard.tag] ?? [];
        const openGaps = standardGaps.filter((gap) => {
          const status = getEffectiveCoverageStatus(gap, fixStatuses);
          return (
            gap.state !== "closed" &&
            status?.state !== DevinActionState.RESOLVED
          );
        });
        const isOpen = expanded[standard.tag] === true;
        const compliant = openGaps.length === 0;
        return (
          <div key={standard.tag} className="border-b border-border-primary last:border-b-0">
            <button
              type="button"
              onClick={() =>
                setExpanded((prev) => ({
                  ...prev,
                  [standard.tag]: !prev[standard.tag],
                }))
              }
              className="flex h-14 w-full items-center justify-between px-4 text-left transition-colors hover:bg-hover-fill cursor-pointer"
            >
              <span className="inline-flex items-center gap-2 text-[14px] font-semibold text-text-primary">
                {isOpen ? (
                  <ChevronDownIcon className="size-4 text-text-secondary" aria-hidden />
                ) : (
                  <ChevronRightIcon className="size-4 text-text-secondary" aria-hidden />
                )}
                {standard.label}
              </span>
              {compliant ? (
                <span className="rounded-md bg-brand-green/15 px-2 py-0.5 text-[12px] font-medium text-brand-green">
                  Compliant
                </span>
              ) : (
                <span className="rounded-md bg-amber-500/15 px-2 py-0.5 text-[12px] font-medium text-amber-300">
                  {openGaps.length}
                </span>
              )}
            </button>
            {isOpen && (
              <div className="border-t border-border-primary">
                {standardGaps.length === 0 ? (
                  <div className="px-10 py-4 text-[13px] text-text-secondary">
                    No open coverage gaps.
                  </div>
                ) : (
                  standardGaps.map((gap) => (
                    <CoverageGapRow
                      key={gap.id}
                      gap={gap}
                      status={getEffectiveCoverageStatus(gap, fixStatuses)}
                      insight={(() => {
                        const sessionId =
                          getEffectiveCoverageStatus(gap, fixStatuses)
                            ?.session_id ?? null;
                        return sessionId ? insights[sessionId] : null;
                      })()}
                      loadingInsights={(() => {
                        const sessionId =
                          getEffectiveCoverageStatus(gap, fixStatuses)
                            ?.session_id ?? null;
                        return sessionId
                          ? insightLoadingBySession[sessionId] === true
                          : false;
                      })()}
                      onAssign={() => onAssign(gap.id)}
                      onGenerateInsights={onGenerateInsights}
                    />
                  ))
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

function CoverageGapRow({
  gap,
  status,
  insight,
  loadingInsights,
  onAssign,
  onGenerateInsights,
}: {
  gap: ComplianceGap;
  status: FixIssueStatus | undefined;
  insight: SessionInsightsResponse | null;
  loadingInsights: boolean;
  onAssign: () => void;
  onGenerateInsights: (sessionId: string) => void;
}) {
  const state = status?.state ?? DevinActionState.NOT_FIXED;
  const sessionId = status?.session_id ?? null;
  const prUrl = status?.pr_url ?? gap.open_pr_url ?? gap.linked_pr_url;
  return (
    <div className="grid min-h-14 grid-cols-[minmax(0,1fr)_180px_180px] items-center gap-4 border-b border-border-secondary px-10 py-3 text-[13px] last:border-b-0">
      <a
        href={gap.html_url}
        target="_blank"
        rel="noreferrer noopener"
        className="min-w-0 truncate leading-5 text-text-primary hover:underline"
        title={gap.title}
      >
        <span className="text-text-secondary">#{gap.number}</span> {gap.title}
      </a>
      <div className="flex justify-end">
        <StatusBadge status={status} />
      </div>
      <div className="flex flex-wrap items-center justify-end gap-2">
        {state === DevinActionState.NOT_FIXED ? (
          <button
            type="button"
            onClick={onAssign}
            className="text-[12px] font-medium text-white underline-offset-4 hover:underline cursor-pointer"
            title={
              status?.error ? `Previous attempt failed: ${status.error}` : undefined
            }
          >
            Assign
          </button>
        ) : null}
        {status?.session_url ? (
          <a
            href={status.session_url}
            target="_blank"
            rel="noreferrer noopener"
            className="text-[12px] font-medium text-white underline-offset-4 hover:underline"
          >
            Session
          </a>
        ) : null}
        {prUrl ? (
          <a
            href={prUrl}
            target="_blank"
            rel="noreferrer noopener"
            className="text-[12px] font-medium text-white underline-offset-4 hover:underline"
          >
            Review PR
          </a>
        ) : null}
        {sessionId && state !== DevinActionState.FIXING ? (
          <button
            type="button"
            onClick={() => onGenerateInsights(sessionId)}
            disabled={loadingInsights}
            className="text-[12px] font-medium text-text-secondary underline-offset-4 hover:text-text-primary hover:underline disabled:opacity-60 cursor-pointer"
          >
            {loadingInsights
              ? "Generating..."
              : insight
                ? "Refresh Insights"
                : "Generate Insights"}
          </button>
        ) : null}
      </div>
    </div>
  );
}

function InsightsPanel({
  insights,
}: {
  insights: Record<string, SessionInsightsResponse>;
}) {
  const entries = Object.values(insights);
  const latest = entries[entries.length - 1] ?? null;
  const raw = latest?.raw ?? null;
  const analysis = raw?.analysis as
    | {
        classification?: { category?: string };
        issues?: unknown[];
        suggested_prompt?: { suggested_prompt?: string };
      }
    | undefined;

  return (
    <div className="rounded-lg border border-border-primary bg-elevated p-4">
      <div className="flex items-center gap-2">
        <CheckCircle2Icon className="size-4 text-brand-green" aria-hidden />
        <h2 className="text-[15px] font-semibold text-text-primary">
          Session Insights
        </h2>
      </div>
      {!latest ? (
        <div className="mt-4 text-[13px] text-text-secondary">
          Generate insights from a completed session to populate this panel.
        </div>
      ) : latest.error ? (
        <div className="mt-4 text-[13px] text-destructive">{latest.error}</div>
      ) : (
        <div className="mt-4 grid grid-cols-[180px_minmax(0,1fr)] gap-4">
          <div className="space-y-2 text-[12px]">
            <InsightStat label="Session" value={latest.session_id} />
            <InsightStat
              label="Size"
              value={String(raw?.session_size ?? "pending")}
            />
            <InsightStat
              label="ACUs"
              value={formatAcus(Number(raw?.acus_consumed ?? 0))}
            />
            <InsightStat
              label="Category"
              value={String(analysis?.classification?.category ?? raw?.category ?? "pending")}
            />
            <InsightStat
              label="Issues"
              value={String(Array.isArray(analysis?.issues) ? analysis.issues.length : 0)}
            />
          </div>
          <div className="min-w-0 rounded-md border border-border-secondary bg-page-bg p-3">
            <div className="text-[11px] font-medium text-text-secondary">
              Suggested prompt improvement
            </div>
            <p className="mt-2 max-h-36 overflow-auto text-[12px] leading-5 text-text-primary">
              {analysis?.suggested_prompt?.suggested_prompt ??
                "Insights are generating or not yet available for this session."}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

function InsightStat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-text-disabled">{label}</div>
      <div className="truncate font-medium text-text-primary" title={value}>
        {value}
      </div>
    </div>
  );
}

interface PlaybookDraft {
  playbookId?: string;
  title: string;
  body: string;
  macro: string;
}

function PlaybooksPanel({
  playbooks,
  status,
  error,
  onLoadPlaybook,
  onSavePlaybook,
}: {
  playbooks: DevinPlaybook[];
  status: string;
  error: string | null;
  onLoadPlaybook: (playbookId: string) => Promise<DevinPlaybook>;
  onSavePlaybook: (
    payload: PlaybookPayload,
    playbookId?: string
  ) => Promise<DevinPlaybook>;
}) {
  const [draft, setDraft] = useState<PlaybookDraft | null>(null);
  const [openingId, setOpeningId] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [editorError, setEditorError] = useState<string | null>(null);

  const sortedPlaybooks = useMemo(
    () =>
      [...playbooks].sort(
        (a, b) => (b.updated_at ?? 0) - (a.updated_at ?? 0)
      ),
    [playbooks]
  );

  const openNewPlaybook = useCallback(() => {
    setEditorError(null);
    setDraft({
      title: "",
      body: "",
      macro: "",
    });
  }, []);

  const openPlaybook = useCallback(
    async (playbook: DevinPlaybook) => {
      setOpeningId(playbook.playbook_id);
      setEditorError(null);
      try {
        const details = await onLoadPlaybook(playbook.playbook_id);
        setDraft({
          playbookId: details.playbook_id,
          title: details.title,
          body: details.body ?? "",
          macro: details.macro ?? "",
        });
      } catch (err) {
        setDraft({
          playbookId: playbook.playbook_id,
          title: playbook.title,
          body: playbook.body ?? "",
          macro: playbook.macro ?? "",
        });
        setEditorError(
          err instanceof Error
            ? err.message
            : "Unable to refresh the playbook before editing."
        );
      } finally {
        setOpeningId(null);
      }
    },
    [onLoadPlaybook]
  );

  const saveDraft = useCallback(
    async (event: FormEvent<HTMLFormElement>) => {
      event.preventDefault();
      if (!draft) return;
      setIsSaving(true);
      setEditorError(null);
      try {
        const macro = draft.macro.trim();
        if (macro && !/^![A-Za-z0-9_-]+$/.test(macro)) {
          setEditorError(
            "Macro must start with ! and use only letters, numbers, underscores, or hyphens."
          );
          return;
        }
        const payload: PlaybookPayload = {
          title: draft.title.trim(),
          body: draft.body,
          macro: macro || null,
        };
        await onSavePlaybook(payload, draft.playbookId);
        setDraft(null);
      } catch (err) {
        setEditorError(err instanceof Error ? err.message : "Unknown error");
      } finally {
        setIsSaving(false);
      }
    },
    [draft, onSavePlaybook]
  );

  return (
    <div className="rounded-lg border border-border-primary bg-elevated p-4">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <BookOpenIcon className="size-4 text-brand-blue" aria-hidden />
          <h2 className="text-[15px] font-semibold text-text-primary">
            Playbooks
          </h2>
        </div>
        <div className="flex items-center gap-2">
          <ActionButton variant="secondary" onClick={openNewPlaybook}>
            <PlusIcon className="size-3.5" aria-hidden />
            New
          </ActionButton>
        </div>
      </div>

      {error ? (
        <div className="mt-3 rounded-md border border-border-primary bg-page-bg px-3 py-2 text-[12px] text-text-secondary">
          Devin playbooks require a service user with
          ManageAccountPlaybooks permission. {error}
        </div>
      ) : null}

      <div className="mt-4 overflow-hidden rounded-md border border-border-secondary">
        {status === "loading" && sortedPlaybooks.length === 0 ? (
          <div className="flex h-24 items-center justify-center gap-2 text-[13px] text-text-secondary">
            <LoaderIcon className="size-4 animate-spin" aria-hidden />
            Loading playbooks
          </div>
        ) : sortedPlaybooks.length === 0 ? (
          <div className="px-4 py-5 text-[13px] text-text-secondary">
            No playbooks available yet.
          </div>
        ) : (
          sortedPlaybooks.map((playbook) => (
            <div
              key={playbook.playbook_id}
              className="grid min-h-12 grid-cols-[minmax(0,1fr)_32px] items-center gap-3 border-b border-border-secondary px-3 py-2 last:border-b-0"
            >
              <div className="min-w-0 truncate text-[13px] font-medium text-text-primary">
                {playbook.title}
              </div>
              <button
                type="button"
                onClick={() => void openPlaybook(playbook)}
                disabled={openingId === playbook.playbook_id}
                className="inline-flex size-8 items-center justify-center rounded-md text-text-secondary hover:bg-hover-fill hover:text-text-primary disabled:opacity-60 cursor-pointer"
                aria-label={`Open ${playbook.title}`}
              >
                {openingId === playbook.playbook_id ? (
                  <LoaderIcon className="size-3.5 animate-spin" aria-hidden />
                ) : (
                  <PencilIcon className="size-3.5" aria-hidden />
                )}
              </button>
            </div>
          ))
        )}
      </div>

      {draft ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 px-6 py-8">
          <form
            onSubmit={(event) => void saveDraft(event)}
            className="flex max-h-[90vh] w-full max-w-3xl flex-col rounded-lg border border-border-primary bg-elevated shadow-2xl"
            role="dialog"
            aria-modal="true"
            aria-label="Edit playbook"
          >
            <div className="flex items-center justify-between border-b border-border-primary px-5 py-4">
              <h3 className="text-[16px] font-semibold text-text-primary">
                {draft.playbookId ? "Edit Playbook" : "New Playbook"}
              </h3>
              <button
                type="button"
                onClick={() => setDraft(null)}
                className="rounded-md p-1 text-text-secondary hover:bg-hover-fill hover:text-text-primary cursor-pointer"
                aria-label="Close playbook editor"
              >
                <XIcon className="size-4" aria-hidden />
              </button>
            </div>
            <div className="min-h-0 flex-1 space-y-4 overflow-auto px-5 py-4">
              <label className="block">
                <span className="text-[12px] font-medium text-text-secondary">
                  Title
                </span>
                <input
                  value={draft.title}
                  onChange={(event) =>
                    setDraft((prev) =>
                      prev ? { ...prev, title: event.target.value } : prev
                    )
                  }
                  className="mt-1 h-9 w-full rounded-md border border-border-primary bg-page-bg px-3 text-[13px] text-text-primary outline-none focus:border-brand-blue"
                  required
                />
              </label>
              <label className="block">
                <span className="text-[12px] font-medium text-text-secondary">
                  Macro
                </span>
                <input
                  value={draft.macro}
                  onChange={(event) =>
                    setDraft((prev) =>
                      prev ? { ...prev, macro: event.target.value } : prev
                    )
                  }
                  placeholder="!bofa_coverage"
                  className="mt-1 h-9 w-full rounded-md border border-border-primary bg-page-bg px-3 text-[13px] text-text-primary outline-none placeholder:text-text-disabled focus:border-brand-blue"
                />
              </label>
              <label className="block">
                <span className="text-[12px] font-medium text-text-secondary">
                  Body
                </span>
                <textarea
                  value={draft.body}
                  onChange={(event) =>
                    setDraft((prev) =>
                      prev ? { ...prev, body: event.target.value } : prev
                    )
                  }
                  className="mt-1 min-h-[300px] w-full resize-y rounded-md border border-border-primary bg-page-bg px-3 py-2 font-mono text-[12px] leading-5 text-text-primary outline-none focus:border-brand-blue"
                  required
                />
              </label>
              {editorError ? (
                <div className="rounded-md border border-border-primary bg-page-bg px-3 py-2 text-[12px] text-destructive">
                  {editorError}
                </div>
              ) : null}
            </div>
            <div className="flex items-center justify-end gap-2 border-t border-border-primary px-5 py-4">
              <ActionButton variant="secondary" onClick={() => setDraft(null)}>
                Cancel
              </ActionButton>
              <button
                type="submit"
                disabled={
                  isSaving || !draft.title.trim() || !draft.body.trim()
                }
                className="inline-flex h-8 items-center justify-center gap-1.5 rounded-md bg-brand-blue px-3 text-[13px] font-medium text-white transition-colors hover:bg-brand-blue/90 disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
              >
                {isSaving ? (
                  <LoaderIcon className="size-3.5 animate-spin" aria-hidden />
                ) : (
                  <SaveIcon className="size-3.5" aria-hidden />
                )}
                Save
              </button>
            </div>
          </form>
        </div>
      ) : null}
    </div>
  );
}

export function CoveragePage() {
  const {
    gaps,
    fixStatuses,
    analytics,
    insights,
    playbooks,
    syncStatus,
    seedStatus,
    playbooksStatus,
    insightLoadingBySession,
    playbooksError,
    error,
    sync,
    seed,
    startFix,
    generateInsights,
    loadPlaybook,
    savePlaybook,
  } = useCoverageDemo();

  const sortedGaps = useMemo(
    () => [...gaps].sort((a, b) => a.number - b.number),
    [gaps]
  );

  const assignableIds = useMemo(
    () =>
      sortedGaps
        .filter((gap) => isAssignableCoverageGap(gap, fixStatuses))
        .map((gap) => gap.id),
    [fixStatuses, sortedGaps]
  );

  const handleAssignAll = useCallback(() => {
    void startFix(assignableIds);
  }, [assignableIds, startFix]);

  const localMetrics =
    analytics?.local ??
    ({
      total_gaps: sortedGaps.length,
      open_gaps: sortedGaps.filter((gap) => gap.state === "open").length,
      resolved_gaps: sortedGaps.filter((gap) => gap.state === "closed").length,
      sessions_started: Object.values(fixStatuses).filter((status) => status.session_id)
        .length,
      sessions_running: Object.values(fixStatuses).filter(
        (status) =>
          status.state === DevinActionState.REQUEST_SENT ||
          status.state === DevinActionState.FIXING
      ).length,
      prs_ready: Object.values(fixStatuses).filter(
        (status) =>
          status.state === DevinActionState.FIXED ||
          status.state === DevinActionState.RESOLVED
      ).length,
      acus_consumed: Object.values(fixStatuses).reduce(
        (total, status) => total + (status.acus_consumed ?? 0),
        0
      ),
      avg_acus_per_session: null,
    } satisfies LocalCoverageMetrics);

  return (
    <div className="flex-1 overflow-auto">
      <div className="max-w-7xl mx-auto px-8 py-8">
        <CoverageToolbar
          error={error}
          seedStatus={seedStatus}
          syncStatus={syncStatus}
          assignableCount={assignableIds.length}
          onSeed={() => void seed()}
          onSync={() => void sync()}
          onAssignAll={handleAssignAll}
        />

        <div className="mt-5 h-px bg-border-secondary" />

        <div className="mt-6">
          <SummaryStrip metrics={localMetrics} />
        </div>

        <div className="mt-6">
          <CoverageTable
            gaps={sortedGaps}
            fixStatuses={fixStatuses}
            insights={insights}
            insightLoadingBySession={insightLoadingBySession}
            onAssign={(gapId) => void startFix([gapId])}
            onGenerateInsights={(sessionId) => void generateInsights(sessionId)}
          />
        </div>

        <div className="mt-6 grid grid-cols-[minmax(0,1.05fr)_minmax(420px,0.95fr)] gap-4">
          <InsightsPanel insights={insights} />
          <PlaybooksPanel
            playbooks={playbooks}
            status={playbooksStatus}
            error={playbooksError}
            onLoadPlaybook={loadPlaybook}
            onSavePlaybook={savePlaybook}
          />
        </div>
      </div>
    </div>
  );
}
