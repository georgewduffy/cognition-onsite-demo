import { useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  flexRender,
  getCoreRowModel,
  useReactTable,
  type ColumnDef,
  type RowSelectionState,
  type Updater,
} from "@tanstack/react-table";

import type { FixIssueStatus, VulnerabilityIssue } from "@/api/client";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";
import { getEffectiveFixStatus } from "@/lib/vulnerability-status";
import {
  RowAction,
  StatusBadge,
  TypeBadge,
} from "@/pages/vulnerability-row-status";

declare module "@tanstack/react-table" {
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  interface ColumnMeta<TData, TValue> {
    className?: string;
  }
}

interface RowContext {
  fixStatuses: Record<number, FixIssueStatus>;
}

function buildColumns(ctx: RowContext): ColumnDef<VulnerabilityIssue>[] {
  return [
    {
      id: "select",
      header: ({ table }) => (
        <Checkbox
          aria-label="Select all"
          checked={table.getIsAllPageRowsSelected()}
          indeterminate={
            !table.getIsAllPageRowsSelected() &&
            table.getIsSomePageRowsSelected()
          }
          onCheckedChange={(checked) =>
            table.toggleAllPageRowsSelected(checked === true)
          }
        />
      ),
      cell: ({ row }) => (
        <Checkbox
          aria-label={`Select issue #${row.original.number}`}
          checked={row.getIsSelected()}
          onCheckedChange={(checked) => row.toggleSelected(checked === true)}
        />
      ),
      enableSorting: false,
      meta: { className: "w-12" },
    },
    {
      accessorKey: "title",
      header: "Issue",
      meta: { className: "w-auto min-w-[320px] whitespace-normal" },
      cell: ({ row }) => {
        const { html_url, title, number, vulnerability_type } = row.original;
        return (
          <div className="flex flex-col items-start gap-2">
            <a
              href={html_url}
              target="_blank"
              rel="noreferrer noopener"
              className="block whitespace-normal break-words leading-5 text-text-primary hover:underline"
              title={title}
            >
              <span className="text-text-secondary">#{number}</span>{" "}
              <span>{title}</span>
            </a>
            <TypeBadge label={vulnerability_type} />
          </div>
        );
      },
    },
    {
      id: "status",
      header: "Status",
      meta: { className: "w-1/5 min-w-[220px] text-right" },
      cell: ({ row }) => (
        <StatusBadge
          status={getEffectiveFixStatus(row.original, ctx.fixStatuses)}
        />
      ),
    },
  ];
}

interface VulnerabilitiesTableProps {
  issues: VulnerabilityIssue[];
  fixStatuses: Record<number, FixIssueStatus>;
  onFix: (issueIds: number[]) => void;
  rowSelection: RowSelectionState;
  onRowSelectionChange: (updater: Updater<RowSelectionState>) => void;
}

export function VulnerabilitiesTable({
  issues,
  fixStatuses,
  onFix,
  rowSelection,
  onRowSelectionChange,
}: VulnerabilitiesTableProps) {
  const data = useMemo(
    () => [...issues].sort((a, b) => a.number - b.number),
    [issues]
  );
  const columns = useMemo(
    () => buildColumns({ fixStatuses }),
    [fixStatuses]
  );

  // eslint-disable-next-line react-hooks/incompatible-library -- TanStack Table owns its internal row model; we do not pass table helpers into memoized children.
  const table = useReactTable({
    data,
    columns,
    state: { rowSelection },
    onRowSelectionChange,
    getRowId: (row) => String(row.id),
    getCoreRowModel: getCoreRowModel(),
  });

  const wrapperRef = useRef<HTMLDivElement>(null);
  const [headerH, setHeaderH] = useState(41);
  const [rowHs, setRowHs] = useState<number[]>([]);

  useLayoutEffect(() => {
    const el = wrapperRef.current;
    if (!el) return;
    const thead = el.querySelector("thead tr");
    if (thead) setHeaderH(thead.getBoundingClientRect().height);
    const trs = el.querySelectorAll("tbody tr");
    setRowHs(
      Array.from(trs).map((tr) => tr.getBoundingClientRect().height)
    );
  }, [data, columns]);

  const rows = table.getRowModel().rows;

  return (
    <div className="grid grid-cols-[minmax(0,1fr)_4rem] items-start gap-3">
      <div
        ref={wrapperRef}
        className="rounded-lg border border-border-primary bg-elevated"
      >
        <Table className="table-fixed">
          <TableHeader>
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow
                key={headerGroup.id}
                className="border-border-primary hover:bg-transparent"
              >
                {headerGroup.headers.map((header) => (
                  <TableHead
                    key={header.id}
                    className={cn(
                      "h-10 px-4 text-[12px] font-medium text-text-secondary",
                      header.column.columnDef.meta?.className
                    )}
                  >
                    {header.isPlaceholder
                      ? null
                      : flexRender(
                          header.column.columnDef.header,
                          header.getContext()
                        )}
                  </TableHead>
                ))}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {rows.length === 0 ? (
              <TableRow className="border-border-primary hover:bg-transparent">
                <TableCell
                  colSpan={columns.length}
                  className="h-24 px-4 text-center text-[13px] text-text-secondary"
                >
                  No vulnerabilities yet. Click the sync button to fetch them
                  from GitHub.
                </TableCell>
              </TableRow>
            ) : (
              rows.map((row) => (
                <TableRow
                  key={row.id}
                  data-state={row.getIsSelected() ? "selected" : undefined}
                  className="border-border-primary text-[13px] text-text-primary hover:bg-hover-fill"
                >
                  {row.getVisibleCells().map((cell) => (
                    <TableCell
                      key={cell.id}
                      className={cn(
                        "h-20 px-4 py-4 align-middle",
                        cell.column.columnDef.meta?.className
                      )}
                    >
                      {flexRender(
                        cell.column.columnDef.cell,
                        cell.getContext()
                      )}
                    </TableCell>
                  ))}
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
      {rows.length > 0 && (
        <div className="flex flex-col">
          <div style={{ height: headerH }} />
          {rows.map((row, i) => (
            <div
              key={row.id}
              className="flex items-center"
              style={{ height: rowHs[i] ?? 81 }}
            >
              <RowAction
                fixStatus={getEffectiveFixStatus(row.original, fixStatuses)}
                onResolve={() => onFix([row.original.id])}
              />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
