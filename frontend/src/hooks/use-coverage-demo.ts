import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  createCompliancePlaybook,
  DevinActionState,
  fetchComplianceAnalytics,
  fetchComplianceFixStatuses,
  fetchComplianceGaps,
  fetchComplianceInsights,
  fetchCompliancePlaybook,
  fetchCompliancePlaybooks,
  generateComplianceInsights,
  seedComplianceGaps,
  startComplianceFixes,
  updateCompliancePlaybook,
  type ComplianceAnalytics,
  type ComplianceGap,
  type DevinPlaybook,
  type FixIssueStatus,
  type PlaybookPayload,
  type SessionInsightsResponse,
} from "@/api/client";

const SUCCESS_DURATION_MS = 5000;
const FIX_POLL_INTERVAL_MS = 4000;
const ANALYTICS_REFRESH_INTERVAL_MS = 12000;

export type CoverageSyncStatus = "idle" | "loading" | "success";

interface SyncOptions {
  silent?: boolean;
}

function emptyStatus(issueId: number, state: DevinActionState): FixIssueStatus {
  return {
    issue_id: issueId,
    state,
    session_id: null,
    session_url: null,
    pr_url: null,
    acus_consumed: null,
    error: null,
  };
}

export function useCoverageDemo() {
  const [gaps, setGaps] = useState<ComplianceGap[]>([]);
  const [fixStatuses, setFixStatuses] = useState<
    Record<number, FixIssueStatus>
  >({});
  const [analytics, setAnalytics] = useState<ComplianceAnalytics | null>(null);
  const [insights, setInsights] = useState<
    Record<string, SessionInsightsResponse>
  >({});
  const [playbooks, setPlaybooks] = useState<DevinPlaybook[]>([]);
  const [syncStatus, setSyncStatus] = useState<CoverageSyncStatus>("idle");
  const [seedStatus, setSeedStatus] = useState<CoverageSyncStatus>("idle");
  const [analyticsStatus, setAnalyticsStatus] =
    useState<CoverageSyncStatus>("idle");
  const [playbooksStatus, setPlaybooksStatus] =
    useState<CoverageSyncStatus>("idle");
  const [insightLoadingBySession, setInsightLoadingBySession] = useState<
    Record<string, boolean>
  >({});
  const [playbooksError, setPlaybooksError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const successTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const refreshAnalytics = useCallback(async () => {
    setAnalyticsStatus("loading");
    try {
      const data = await fetchComplianceAnalytics();
      setAnalytics(data);
      setAnalyticsStatus("success");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
      setAnalyticsStatus("idle");
    }
  }, []);

  const sync = useCallback(
    async (options?: SyncOptions) => {
      const silent = options?.silent === true;
      if (successTimerRef.current) {
        clearTimeout(successTimerRef.current);
        successTimerRef.current = null;
      }
      if (!silent) {
        setSyncStatus("loading");
        setError(null);
      }
      try {
        const data = await fetchComplianceGaps();
        setGaps(data);
        const hydrated = await fetchComplianceFixStatuses(
          data.map((gap) => gap.id)
        ).catch(() => ({} as Record<number, FixIssueStatus>));
        setFixStatuses((prev) => ({ ...prev, ...hydrated }));
        await refreshAnalytics();
        if (!silent) {
          setSyncStatus("success");
          successTimerRef.current = setTimeout(() => {
            setSyncStatus("idle");
            successTimerRef.current = null;
          }, SUCCESS_DURATION_MS);
        }
      } catch (err) {
        if (!silent) {
          setError(err instanceof Error ? err.message : "Unknown error");
          setSyncStatus("idle");
        }
      }
    },
    [refreshAnalytics]
  );

  const seed = useCallback(async () => {
    setSeedStatus("loading");
    setError(null);
    try {
      await seedComplianceGaps();
      setSeedStatus("success");
      await sync({ silent: true });
      setTimeout(() => setSeedStatus("idle"), SUCCESS_DURATION_MS);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unknown error");
      setSeedStatus("idle");
    }
  }, [sync]);

  const startFix = useCallback(async (issueIds: number[]) => {
    if (issueIds.length === 0) return;
    setFixStatuses((prev) => {
      const next = { ...prev };
      for (const id of issueIds) {
        next[id] = emptyStatus(id, DevinActionState.REQUEST_SENT);
      }
      return next;
    });
    try {
      const statuses = await startComplianceFixes(issueIds);
      setFixStatuses((prev) => {
        const next = { ...prev };
        for (const id of issueIds) {
          next[id] =
            statuses[id] ??
            ({
              ...emptyStatus(id, DevinActionState.NOT_FIXED),
              error: "No status returned from backend",
            } satisfies FixIssueStatus);
        }
        return next;
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unknown error";
      setFixStatuses((prev) => {
        const next = { ...prev };
        for (const id of issueIds) {
          next[id] = {
            ...emptyStatus(id, DevinActionState.NOT_FIXED),
            error: message,
          };
        }
        return next;
      });
    }
  }, []);

  const generateInsights = useCallback(async (sessionId: string) => {
    setInsightLoadingBySession((prev) => ({ ...prev, [sessionId]: true }));
    setError(null);
    try {
      const generation = await generateComplianceInsights(sessionId);
      const details = generation.error
        ? generation
        : await fetchComplianceInsights(sessionId).catch(() => generation);
      setInsights((prev) => ({ ...prev, [sessionId]: details }));
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unknown error";
      setInsights((prev) => ({
        ...prev,
        [sessionId]: {
          session_id: sessionId,
          status: null,
          raw: null,
          error: message,
        },
      }));
    } finally {
      setInsightLoadingBySession((prev) => ({
        ...prev,
        [sessionId]: false,
      }));
    }
  }, []);

  const loadPlaybooks = useCallback(async () => {
    setPlaybooksStatus("loading");
    setPlaybooksError(null);
    try {
      const data = await fetchCompliancePlaybooks();
      if (!data.available) {
        setPlaybooks([]);
        setPlaybooksError(
          data.error ??
            "Devin org playbooks are not available for this service user."
        );
      } else {
        setPlaybooks(data.items);
      }
      setPlaybooksStatus("success");
    } catch (err) {
      setPlaybooksError(err instanceof Error ? err.message : "Unknown error");
      setPlaybooksStatus("idle");
    }
  }, []);

  const loadPlaybook = useCallback(async (playbookId: string) => {
    return fetchCompliancePlaybook(playbookId);
  }, []);

  const savePlaybook = useCallback(
    async (payload: PlaybookPayload, playbookId?: string) => {
      const saved = playbookId
        ? await updateCompliancePlaybook(playbookId, payload)
        : await createCompliancePlaybook(payload);
      setPlaybooks((prev) => {
        const index = prev.findIndex(
          (playbook) => playbook.playbook_id === saved.playbook_id
        );
        if (index === -1) {
          return [saved, ...prev];
        }
        const next = [...prev];
        next[index] = saved;
        return next;
      });
      setPlaybooksError(null);
      return saved;
    },
    []
  );

  const activePollKey = useMemo(() => {
    return Object.values(fixStatuses)
      .filter(
        (status) =>
          status.state === DevinActionState.FIXING ||
          status.state === DevinActionState.REQUEST_SENT ||
          status.state === DevinActionState.FIXED
      )
      .map((status) => status.issue_id)
      .sort((a, b) => a - b)
      .join(",");
  }, [fixStatuses]);

  useEffect(() => {
    void sync();
  }, [sync]);

  useEffect(() => {
    void loadPlaybooks();
  }, [loadPlaybooks]);

  useEffect(() => {
    if (!activePollKey) return;
    const ids = activePollKey.split(",").map(Number);
    let cancelled = false;
    const interval = setInterval(async () => {
      const results = await fetchComplianceFixStatuses(ids).catch(
        () => ({} as Record<number, FixIssueStatus>)
      );
      if (cancelled) return;
      setFixStatuses((prev) => ({ ...prev, ...results }));
    }, FIX_POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [activePollKey]);

  useEffect(() => {
    const interval = setInterval(() => {
      void refreshAnalytics();
    }, ANALYTICS_REFRESH_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [refreshAnalytics]);

  return {
    gaps,
    fixStatuses,
    analytics,
    insights,
    playbooks,
    syncStatus,
    seedStatus,
    analyticsStatus,
    playbooksStatus,
    insightLoadingBySession,
    playbooksError,
    error,
    sync,
    seed,
    startFix,
    generateInsights,
    refreshAnalytics,
    loadPlaybooks,
    loadPlaybook,
    savePlaybook,
  };
}
