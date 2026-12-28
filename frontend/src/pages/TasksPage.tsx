import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Check, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { tasksApi } from "../api/endpoints";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useToast } from "../components/ToastContext";
import type { Task, TaskPriority, TaskStatus } from "../types/api";

const taskSchema = z.object({
  title: z.string().min(1, "Title is required.").max(200),
  description: z.string().max(4000).optional(),
  priority: z.enum(["low", "medium", "high", "urgent"]),
  category: z.string().max(80).optional(),
});

type TaskFormValues = z.infer<typeof taskSchema>;

export function TasksPage() {
  const queryClient = useQueryClient();
  const { showToast } = useToast();

  const [statusFilter, setStatusFilter] = useState<TaskStatus | "">("");
  const [priorityFilter, setPriorityFilter] = useState<TaskPriority | "">("");
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState("created_at");
  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [deletingTask, setDeletingTask] = useState<Task | null>(null);

  const tasksQuery = useQuery({
    queryKey: ["tasks", { statusFilter, priorityFilter, search, sortBy }],
    queryFn: () =>
      tasksApi.list({
        page: 1,
        page_size: 50,
        status: statusFilter,
        priority: priorityFilter,
        search: search || undefined,
        sort_by: sortBy,
        sort_order: "desc",
      }),
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<TaskFormValues>({
    resolver: zodResolver(taskSchema),
    defaultValues: { priority: "medium" },
  });

  const createMutation = useMutation({
    mutationFn: tasksApi.create,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["tasks"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      reset({ title: "", description: "", priority: "medium", category: "" });
      showToast("Task created.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Task> }) =>
      tasksApi.update(id, data),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["tasks"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      setEditingTask(null);
      reset({ title: "", description: "", priority: "medium", category: "" });
      showToast("Task updated.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const deleteMutation = useMutation({
    mutationFn: tasksApi.remove,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["tasks"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics"] });
      setDeletingTask(null);
      showToast("Task deleted.");
    },
    onError: (err: Error) => showToast(err.message, "error"),
  });

  const onSubmit = (values: TaskFormValues) => {
    const payload = {
      title: values.title,
      description: values.description || null,
      priority: values.priority,
      category: values.category || null,
    };
    if (editingTask) {
      updateMutation.mutate({ id: editingTask.id, data: payload });
    } else {
      createMutation.mutate(payload);
    }
  };

  const startEdit = (task: Task) => {
    setEditingTask(task);
    reset({
      title: task.title,
      description: task.description ?? "",
      priority: task.priority,
      category: task.category ?? "",
    });
  };

  const tasks = tasksQuery.data?.items ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Tasks</h1>
        <p className="text-sm text-slate-500">Organize assignments, deadlines, and priorities.</p>
      </div>

      {/* Create / Edit Form */}
      <form
        onSubmit={handleSubmit(onSubmit)}
        className="rounded-xl border border-slate-200 bg-white p-5 space-y-4"
      >
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">
            {editingTask ? "Edit Task" : "New Task"}
          </h2>
          {editingTask && (
            <button
              type="button"
              onClick={() => {
                setEditingTask(null);
                reset({ title: "", description: "", priority: "medium", category: "" });
              }}
              className="text-xs text-slate-500 hover:text-slate-700"
            >
              Cancel edit
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
          <div className="sm:col-span-2">
            <input
              type="text"
              placeholder="Task title (e.g. Complete OS Lab 3)"
              {...register("title")}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
            {errors.title && <p className="mt-1 text-xs text-red-600">{errors.title.message}</p>}
          </div>
          <div>
            <select
              {...register("priority")}
              aria-label="Priority"
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            >
              <option value="low">Low Priority</option>
              <option value="medium">Medium Priority</option>
              <option value="high">High Priority</option>
              <option value="urgent">Urgent</option>
            </select>
          </div>
          <div>
            <input
              type="text"
              placeholder="Category (e.g. Math)"
              {...register("category")}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <input
            type="text"
            placeholder="Optional notes or details"
            {...register("description")}
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
          />
          <button
            type="submit"
            disabled={createMutation.isPending || updateMutation.isPending}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
          >
            <Plus className="h-4 w-4" />
            <span>{editingTask ? "Save Changes" : "Add Task"}</span>
          </button>
        </div>
      </form>

      {/* Filters */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search tasks..."
            className="w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as TaskStatus | "")}
          aria-label="Filter by status"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="todo">To Do</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
          <option value="archived">Archived</option>
        </select>
        <select
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value as TaskPriority | "")}
          aria-label="Filter by priority"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Priorities</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="urgent">Urgent</option>
        </select>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          aria-label="Sort tasks"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="created_at">Newest</option>
          <option value="priority">Priority</option>
          <option value="due_date">Due Date</option>
          <option value="title">Title</option>
        </select>
      </div>

      {/* Task List */}
      {tasksQuery.isLoading ? (
        <LoadingState label="Loading tasks..." />
      ) : tasksQuery.isError ? (
        <ErrorState onRetry={() => void tasksQuery.refetch()} />
      ) : tasks.length === 0 ? (
        <EmptyState
          title="No matching tasks"
          description="Add a new task above or adjust your search and filter criteria."
        />
      ) : (
        <div className="divide-y divide-slate-200 rounded-xl border border-slate-200 bg-white">
          {tasks.map((task) => {
            const isCompleted = task.status === "completed";
            return (
              <div
                key={task.id}
                className="flex items-center justify-between gap-4 p-4 hover:bg-slate-50/60"
              >
                <div className="flex items-start gap-3 min-w-0">
                  <button
                    type="button"
                    aria-label={isCompleted ? "Mark task incomplete" : "Complete task"}
                    onClick={() =>
                      updateMutation.mutate({
                        id: task.id,
                        data: { status: isCompleted ? "todo" : "completed" },
                      })
                    }
                    className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded border ${
                      isCompleted
                        ? "border-blue-600 bg-blue-600 text-white"
                        : "border-slate-300 bg-white hover:border-blue-500"
                    }`}
                  >
                    {isCompleted && <Check className="h-3.5 w-3.5" />}
                  </button>
                  <div className="min-w-0">
                    <p
                      className={`text-sm font-medium ${
                        isCompleted ? "line-through text-slate-400" : "text-slate-900"
                      }`}
                    >
                      {task.title}
                    </p>
                    {task.description && (
                      <p className="mt-0.5 truncate text-xs text-slate-500">{task.description}</p>
                    )}
                    <div className="mt-1.5 flex flex-wrap gap-2 text-[11px]">
                      <span className="rounded bg-blue-50 px-2 py-0.5 font-medium text-blue-700">
                        {task.priority}
                      </span>
                      {task.category && (
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-600">
                          {task.category}
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-1 shrink-0">
                  <button
                    type="button"
                    aria-label="Edit task"
                    onClick={() => startEdit(task)}
                    className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-700"
                  >
                    <Pencil className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    aria-label="Delete task"
                    onClick={() => setDeletingTask(task)}
                    className="rounded-lg p-1.5 text-slate-500 hover:bg-red-50 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <ConfirmDialog
        open={deletingTask !== null}
        title="Delete task"
        description={`Are you sure you want to delete "${deletingTask?.title}"? This action cannot be undone.`}
        isPending={deleteMutation.isPending}
        onCancel={() => setDeletingTask(null)}
        onConfirm={() => deletingTask && deleteMutation.mutate(deletingTask.id)}
      />
    </div>
  );
}
