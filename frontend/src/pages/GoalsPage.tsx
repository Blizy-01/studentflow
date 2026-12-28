import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Check, Plus, Trash2 } from "lucide-react";
import { goalsApi } from "../api/endpoints";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useToast } from "../components/ToastContext";
import type { Goal } from "../types/api";

const goalSchema = z.object({
  title: z.string().min(1, "Goal title is required.").max(200),
  description: z.string().max(4000).optional(),
  target_date: z.string().optional(),
});

type GoalFormValues = z.infer<typeof goalSchema>;

export function GoalsPage() {
  const queryClient = useQueryClient();
  const { showToast } = useToast();
  const [milestoneInputs, setMilestoneInputs] = useState<Record<string, string>>({});
  const [deletingGoal, setDeletingGoal] = useState<Goal | null>(null);

  const goalsQuery = useQuery({ queryKey: ["goals"], queryFn: goalsApi.list });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<GoalFormValues>({
    resolver: zodResolver(goalSchema),
  });

  const createGoalMutation = useMutation({
    mutationFn: (v: GoalFormValues) =>
      goalsApi.create({
        title: v.title,
        description: v.description || null,
        target_date: v.target_date || null,
        status: "in_progress",
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["goals"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      reset({ title: "", description: "", target_date: "" });
      showToast("Goal created.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const deleteGoalMutation = useMutation({
    mutationFn: goalsApi.remove,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["goals"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      setDeletingGoal(null);
      showToast("Goal deleted.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const addMilestoneMutation = useMutation({
    mutationFn: ({ goalId, title }: { goalId: string; title: string }) =>
      goalsApi.addMilestone(goalId, { title }),
    onSuccess: (_, vars) => {
      void queryClient.invalidateQueries({ queryKey: ["goals"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      setMilestoneInputs((prev) => ({ ...prev, [vars.goalId]: "" }));
      showToast("Milestone added.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const toggleMilestoneMutation = useMutation({
    mutationFn: ({
      goalId,
      milestoneId,
      is_completed,
    }: {
      goalId: string;
      milestoneId: string;
      is_completed: boolean;
    }) => goalsApi.toggleMilestone(goalId, milestoneId, is_completed),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["goals"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const removeMilestoneMutation = useMutation({
    mutationFn: ({ goalId, milestoneId }: { goalId: string; milestoneId: string }) =>
      goalsApi.removeMilestone(goalId, milestoneId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["goals"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      showToast("Milestone removed.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const goals = goalsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Goals & Milestones</h1>
        <p className="text-sm text-slate-500">
          Break large academic objectives into measurable milestones.
        </p>
      </div>

      <form
        onSubmit={handleSubmit((v) => createGoalMutation.mutate(v))}
        className="rounded-xl border border-slate-200 bg-white p-5 space-y-4"
      >
        <h2 className="text-sm font-semibold text-slate-900">Create Goal</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <input
              type="text"
              placeholder="Goal title (e.g. Complete Thesis Draft)"
              {...register("title")}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
            {errors.title && <p className="mt-1 text-xs text-red-600">{errors.title.message}</p>}
          </div>
          <div>
            <input
              type="date"
              {...register("target_date")}
              aria-label="Target date"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Optional description"
              {...register("description")}
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
            <button
              type="submit"
              disabled={createGoalMutation.isPending}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
            >
              <Plus className="h-4 w-4" />
              <span>Add</span>
            </button>
          </div>
        </div>
      </form>

      {goalsQuery.isLoading ? (
        <LoadingState label="Loading goals..." />
      ) : goalsQuery.isError ? (
        <ErrorState onRetry={() => void goalsQuery.refetch()} />
      ) : goals.length === 0 ? (
        <EmptyState
          title="No goals yet"
          description="Create a goal above and add milestones to track your progress."
        />
      ) : (
        <div className="space-y-4">
          {goals.map((goal) => (
            <div key={goal.id} className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">{goal.title}</h3>
                  {goal.description && (
                    <p className="mt-0.5 text-xs text-slate-500">{goal.description}</p>
                  )}
                  <p className="mt-1 text-xs text-slate-400">
                    {goal.completed_milestones} / {goal.total_milestones} milestones completed
                    {goal.target_date ? ` • Target: ${goal.target_date}` : ""}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm font-semibold text-blue-700">
                    {goal.progress_percentage}%
                  </span>
                  <button
                    type="button"
                    aria-label="Delete goal"
                    onClick={() => setDeletingGoal(goal)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              <div className="h-2 w-full rounded-full bg-slate-100">
                <div
                  className="h-2 rounded-full bg-blue-600 transition-all"
                  style={{ width: `${goal.progress_percentage}%` }}
                />
              </div>

              <ul className="space-y-2">
                {goal.milestones.map((m) => (
                  <li
                    key={m.id}
                    className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50/70 px-3 py-2"
                  >
                    <button
                      type="button"
                      onClick={() =>
                        toggleMilestoneMutation.mutate({
                          goalId: goal.id,
                          milestoneId: m.id,
                          is_completed: !m.is_completed,
                        })
                      }
                      className="flex items-center gap-2.5 text-left"
                    >
                      <span
                        className={`flex h-4 w-4 items-center justify-center rounded border ${
                          m.is_completed
                            ? "border-blue-600 bg-blue-600 text-white"
                            : "border-slate-300 bg-white"
                        }`}
                      >
                        {m.is_completed && <Check className="h-3 w-3" />}
                      </span>
                      <span
                        className={`text-sm ${
                          m.is_completed ? "line-through text-slate-400" : "text-slate-800"
                        }`}
                      >
                        {m.title}
                      </span>
                    </button>
                    <button
                      type="button"
                      aria-label="Delete milestone"
                      onClick={() =>
                        removeMilestoneMutation.mutate({ goalId: goal.id, milestoneId: m.id })
                      }
                      className="text-slate-400 hover:text-red-600"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </li>
                ))}
              </ul>

              <div className="flex gap-2">
                <input
                  type="text"
                  value={milestoneInputs[goal.id] ?? ""}
                  onChange={(e) =>
                    setMilestoneInputs((prev) => ({ ...prev, [goal.id]: e.target.value }))
                  }
                  placeholder="Add milestone..."
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
                />
                <button
                  type="button"
                  disabled={!milestoneInputs[goal.id]?.trim() || addMilestoneMutation.isPending}
                  onClick={() => {
                    const title = milestoneInputs[goal.id]?.trim();
                    if (title) addMilestoneMutation.mutate({ goalId: goal.id, title });
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  Add Milestone
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={deletingGoal !== null}
        title="Delete goal"
        description={`Delete "${deletingGoal?.title}" and all of its milestones?`}
        isPending={deleteGoalMutation.isPending}
        onCancel={() => setDeletingGoal(null)}
        onConfirm={() => deletingGoal && deleteGoalMutation.mutate(deletingGoal.id)}
      />
    </div>
  );
}
