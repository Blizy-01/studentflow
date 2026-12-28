import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { CheckCircle2, Flame, Plus, Trash2 } from "lucide-react";
import { habitsApi } from "../api/endpoints";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useToast } from "../components/ToastContext";
import { useAuth } from "../features/auth/AuthContext";
import type { Habit, HabitFrequency } from "../types/api";

const habitSchema = z.object({
  title: z.string().min(1, "Habit title is required.").max(160),
  description: z.string().max(2000).optional(),
  frequency_type: z.enum(["daily", "weekly"]),
  target_per_week: z.coerce.number().int().min(1).max(7).default(7),
});

type HabitFormValues = z.infer<typeof habitSchema>;

function todayIsoInTimezone(timeZone: string): string {
  try {
    return new Intl.DateTimeFormat("en-CA", {
      timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }).format(new Date());
  } catch {
    return new Date().toISOString().slice(0, 10);
  }
}

export function HabitsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const { showToast } = useToast();
  const [deleting, setDeleting] = useState<Habit | null>(null);

  const habitsQuery = useQuery({ queryKey: ["habits"], queryFn: habitsApi.list });

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<HabitFormValues>({
    resolver: zodResolver(habitSchema),
    defaultValues: { frequency_type: "daily", target_per_week: 7 },
  });

  const freq = watch("frequency_type");

  const createMutation = useMutation({
    mutationFn: (v: HabitFormValues) =>
      habitsApi.create({
        title: v.title,
        description: v.description || null,
        frequency_type: v.frequency_type as HabitFrequency,
        target_per_week: v.frequency_type === "daily" ? 7 : v.target_per_week,
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["habits"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      reset({ title: "", description: "", frequency_type: "daily", target_per_week: 7 });
      showToast("Habit created.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const toggleTodayMutation = useMutation({
    mutationFn: async (habit: Habit) => {
      if (habit.metrics.completed_today) {
        await habitsApi.uncomplete(habit.id, todayIsoInTimezone(user?.timezone ?? "UTC"));
      } else {
        await habitsApi.complete(habit.id);
      }
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["habits"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      showToast("Habit updated.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const deleteMutation = useMutation({
    mutationFn: habitsApi.remove,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["habits"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      setDeleting(null);
      showToast("Habit deleted.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const habits = habitsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Habits</h1>
        <p className="text-sm text-slate-500">Build consistency with timezone-aware streak tracking.</p>
      </div>

      {/* Create Habit Form */}
      <form
        onSubmit={handleSubmit((v) => createMutation.mutate(v))}
        className="rounded-xl border border-slate-200 bg-white p-5 space-y-4"
      >
        <h2 className="text-sm font-semibold text-slate-900">New Habit</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
          <div className="sm:col-span-2">
            <input
              type="text"
              placeholder="Habit title (e.g. Review Flashcards)"
              {...register("title")}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
            {errors.title && <p className="mt-1 text-xs text-red-600">{errors.title.message}</p>}
          </div>
          <div>
            <select
              {...register("frequency_type")}
              aria-label="Frequency"
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="daily">Daily</option>
              <option value="weekly">Weekly Target</option>
            </select>
          </div>
          {freq === "weekly" ? (
            <div>
              <input
                type="number"
                min={1}
                max={7}
                {...register("target_per_week")}
                aria-label="Target days per week"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          ) : (
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
            >
              <Plus className="h-4 w-4" />
              <span>Add Habit</span>
            </button>
          )}
        </div>
        {freq === "weekly" && (
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
            >
              <Plus className="h-4 w-4" />
              <span>Add Habit</span>
            </button>
          </div>
        )}
      </form>

      {/* Habit Cards */}
      {habitsQuery.isLoading ? (
        <LoadingState label="Loading habits..." />
      ) : habitsQuery.isError ? (
        <ErrorState onRetry={() => void habitsQuery.refetch()} />
      ) : habits.length === 0 ? (
        <EmptyState
          title="No habits tracked yet"
          description="Create a daily or weekly habit above to start building streaks."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {habits.map((h) => (
            <div
              key={h.id}
              className="rounded-xl border border-slate-200 bg-white p-5 flex flex-col justify-between gap-4"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">{h.title}</h3>
                  <p className="text-xs text-slate-500 mt-0.5 capitalize">
                    {h.frequency_type.replace("_", " ")} • {h.target_per_week}x / week
                  </p>
                </div>
                <button
                  type="button"
                  aria-label="Delete habit"
                  onClick={() => setDeleting(h)}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>

              <div className="grid grid-cols-3 gap-2 rounded-lg bg-slate-50 p-3 text-center">
                <div>
                  <p className="text-xs text-slate-500">Current</p>
                  <p className="mt-0.5 flex items-center justify-center gap-1 text-sm font-semibold text-slate-900">
                    <Flame className="h-3.5 w-3.5 text-blue-600" />
                    {h.metrics.current_streak}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Longest</p>
                  <p className="mt-0.5 text-sm font-semibold text-slate-900">
                    {h.metrics.longest_streak}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-500">Consistency</p>
                  <p className="mt-0.5 text-sm font-semibold text-slate-900">
                    {h.metrics.consistency_percentage}%
                  </p>
                </div>
              </div>

              <button
                type="button"
                disabled={toggleTodayMutation.isPending}
                onClick={() => toggleTodayMutation.mutate(h)}
                className={`flex w-full items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-colors ${
                  h.metrics.completed_today
                    ? "border border-blue-200 bg-blue-50 text-blue-700 hover:bg-blue-100"
                    : "bg-blue-600 text-white hover:bg-blue-700"
                }`}
              >
                <CheckCircle2 className="h-4 w-4" />
                <span>{h.metrics.completed_today ? "Completed Today" : "Mark Complete Today"}</span>
              </button>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={deleting !== null}
        title="Delete habit"
        description={`Delete "${deleting?.title}" and all of its completion history?`}
        isPending={deleteMutation.isPending}
        onCancel={() => setDeleting(null)}
        onConfirm={() => deleting && deleteMutation.mutate(deleting.id)}
      />
    </div>
  );
}
