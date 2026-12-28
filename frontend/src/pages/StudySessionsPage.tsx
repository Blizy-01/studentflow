import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Plus, Trash2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { studyApi } from "../api/endpoints";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useToast } from "../components/ToastContext";
import type { StudySession } from "../types/api";

const studySchema = z.object({
  subject: z.string().min(1, "Subject is required.").max(120),
  duration_minutes: z.coerce
    .number()
    .int("Must be whole minutes.")
    .min(1, "Duration must be at least 1 minute.")
    .max(1440, "Maximum 1440 minutes."),
  notes: z.string().max(4000).optional(),
});

type StudyFormValues = z.infer<typeof studySchema>;

export function StudySessionsPage() {
  const queryClient = useQueryClient();
  const { showToast } = useToast();
  const [subjectFilter, setSubjectFilter] = useState("");
  const [deleting, setDeleting] = useState<StudySession | null>(null);

  const listQuery = useQuery({
    queryKey: ["study-sessions", { subjectFilter }],
    queryFn: () =>
      studyApi.list({ page: 1, page_size: 50, subject: subjectFilter || undefined }),
  });

  const summaryQuery = useQuery({
    queryKey: ["study-summary", { subjectFilter }],
    queryFn: () => studyApi.summary({ subject: subjectFilter || undefined }),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<StudyFormValues>({
    resolver: zodResolver(studySchema),
    defaultValues: { duration_minutes: 45 },
  });

  const createMutation = useMutation({
    mutationFn: (values: StudyFormValues) =>
      studyApi.create({
        subject: values.subject,
        notes: values.notes || null,
        started_at: new Date().toISOString(),
        duration_minutes: values.duration_minutes,
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["study-sessions"] });
      void queryClient.invalidateQueries({ queryKey: ["study-summary"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      reset({ subject: "", duration_minutes: 45, notes: "" });
      showToast("Study session logged.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const deleteMutation = useMutation({
    mutationFn: studyApi.remove,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["study-sessions"] });
      void queryClient.invalidateQueries({ queryKey: ["study-summary"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      setDeleting(null);
      showToast("Study session deleted.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const sessions = listQuery.data?.items ?? [];
  const summary = summaryQuery.data;
  const chartData = [...(summary?.daily ?? [])].reverse().slice(-14);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Study Sessions</h1>
        <p className="text-sm text-slate-500">Log focused study blocks and track duration trends.</p>
      </div>

      {/* Log Session Form */}
      <form
        onSubmit={handleSubmit((v) => createMutation.mutate(v))}
        className="rounded-xl border border-slate-200 bg-white p-5 space-y-4"
      >
        <h2 className="text-sm font-semibold text-slate-900">Record Study Session</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <input
              type="text"
              placeholder="Subject (e.g. Calculus II)"
              {...register("subject")}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
            {errors.subject && (
              <p className="mt-1 text-xs text-red-600">{errors.subject.message}</p>
            )}
          </div>
          <div>
            <input
              type="number"
              min={1}
              max={1440}
              placeholder="Minutes"
              {...register("duration_minutes")}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
            {errors.duration_minutes && (
              <p className="mt-1 text-xs text-red-600">{errors.duration_minutes.message}</p>
            )}
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Optional notes"
              {...register("notes")}
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
            >
              <Plus className="h-4 w-4" />
              <span>Log</span>
            </button>
          </div>
        </div>
      </form>

      {/* Filter & Summary */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <input
          type="search"
          value={subjectFilter}
          onChange={(e) => setSubjectFilter(e.target.value)}
          placeholder="Filter by subject..."
          className="w-full sm:w-72 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
        />
        {summary && (
          <div className="flex gap-4 text-sm">
            <span className="rounded-lg border border-slate-200 bg-white px-3 py-1.5">
              Total: <strong>{summary.total_hours} hrs</strong> ({summary.total_minutes} min)
            </span>
            <span className="rounded-lg border border-slate-200 bg-white px-3 py-1.5">
              Sessions: <strong>{summary.total_sessions}</strong>
            </span>
          </div>
        )}
      </div>

      {/* Chart */}
      {chartData.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">Daily Study Duration (Minutes)</h2>
          <div className="mt-4 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis tick={{ fontSize: 11, fill: "#64748b" }} />
                <Tooltip />
                <Bar dataKey="total_minutes" name="Minutes" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* History List */}
      {listQuery.isLoading ? (
        <LoadingState label="Loading study sessions..." />
      ) : listQuery.isError ? (
        <ErrorState onRetry={() => void listQuery.refetch()} />
      ) : sessions.length === 0 ? (
        <EmptyState
          title="No study sessions found"
          description="Log a study session above to start tracking your study hours."
        />
      ) : (
        <div className="divide-y divide-slate-200 rounded-xl border border-slate-200 bg-white">
          {sessions.map((s) => (
            <div key={s.id} className="flex items-center justify-between gap-4 p-4">
              <div>
                <p className="text-sm font-medium text-slate-900">{s.subject}</p>
                {s.notes && <p className="mt-0.5 text-xs text-slate-500">{s.notes}</p>}
                <p className="mt-1 text-xs text-slate-400">
                  {new Date(s.started_at).toLocaleString()}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <span className="rounded-md bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-700">
                  {s.duration_minutes} min
                </span>
                <button
                  type="button"
                  aria-label="Delete study session"
                  onClick={() => setDeleting(s)}
                  className="rounded-lg p-1.5 text-slate-500 hover:bg-red-50 hover:text-red-600"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={deleting !== null}
        title="Delete study session"
        description={`Remove "${deleting?.subject}" (${deleting?.duration_minutes} min)?`}
        isPending={deleteMutation.isPending}
        onCancel={() => setDeleting(null)}
        onConfirm={() => deleting && deleteMutation.mutate(deleting.id)}
      />
    </div>
  );
}
