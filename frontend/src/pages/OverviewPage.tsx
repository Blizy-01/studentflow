import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { BookOpen, CheckCircle2, Flame, Target } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { analyticsApi, goalsApi, habitsApi, studyApi, tasksApi } from "../api/endpoints";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useAuth } from "../features/auth/AuthContext";

export function OverviewPage() {
  const { user } = useAuth();

  const dailyQuery = useQuery({ queryKey: ["analytics", "daily"], queryFn: analyticsApi.daily });
  const trendsQuery = useQuery({
    queryKey: ["analytics", "trends", 7],
    queryFn: () => analyticsApi.trends(7),
  });
  const tasksQuery = useQuery({
    queryKey: ["tasks", { page: 1, page_size: 5 }],
    queryFn: () => tasksApi.list({ page: 1, page_size: 5 }),
  });
  const habitsQuery = useQuery({ queryKey: ["habits"], queryFn: habitsApi.list });
  const goalsQuery = useQuery({ queryKey: ["goals"], queryFn: goalsApi.list });
  const studyQuery = useQuery({
    queryKey: ["study-sessions", { page: 1, page_size: 4 }],
    queryFn: () => studyApi.list({ page: 1, page_size: 4 }),
  });

  if (dailyQuery.isLoading || trendsQuery.isLoading) {
    return <LoadingState label="Loading your productivity overview..." />;
  }

  if (dailyQuery.isError) {
    return <ErrorState onRetry={() => void dailyQuery.refetch()} />;
  }

  const daily = dailyQuery.data;
  const trends = trendsQuery.data?.points ?? [];
  const tasks = tasksQuery.data?.items ?? [];
  const habits = habitsQuery.data ?? [];
  const goals = goalsQuery.data ?? [];
  const recentSessions = studyQuery.data?.items ?? [];
  const topStreak = habits.reduce((max, h) => Math.max(max, h.metrics.current_streak), 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">
            Welcome back, {user?.full_name.split(" ")[0]}
          </h1>
          <p className="text-sm text-slate-500">
            Here is your live productivity summary ({user?.timezone}).
          </p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/tasks"
            className="rounded-lg bg-blue-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            Manage Tasks
          </Link>
          <Link
            to="/study"
            className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Log Study
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-medium uppercase tracking-wide">Tasks Completed</span>
            <CheckCircle2 className="h-4 w-4 text-blue-600" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-slate-900">
            {daily?.tasks_completed ?? 0}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Overall rate: {daily?.task_completion_rate ?? 0}%
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-medium uppercase tracking-wide">Study Today</span>
            <BookOpen className="h-4 w-4 text-blue-600" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-slate-900">
            {daily?.study_hours ?? 0} hrs
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {daily?.study_minutes ?? 0} mins across {daily?.study_sessions_count ?? 0} sessions
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-medium uppercase tracking-wide">Habit Consistency</span>
            <Flame className="h-4 w-4 text-blue-600" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-slate-900">
            {daily?.habit_consistency_rate ?? 0}%
          </p>
          <p className="mt-1 text-xs text-slate-500">Best active streak: {topStreak} days</p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between text-slate-500">
            <span className="text-xs font-medium uppercase tracking-wide">Goal Progress</span>
            <Target className="h-4 w-4 text-blue-600" />
          </div>
          <p className="mt-2 text-2xl font-semibold text-slate-900">
            {daily?.average_goal_progress ?? 0}%
          </p>
          <p className="mt-1 text-xs text-slate-500">{daily?.active_goals ?? 0} active goals</p>
        </div>
      </div>

      {/* Weekly Chart + Recent Tasks */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2">
          <h2 className="text-sm font-semibold text-slate-900">7-Day Study Minutes</h2>
          <p className="text-xs text-slate-500">Real study duration logged per day</p>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis tick={{ fontSize: 11, fill: "#64748b" }} />
                <Tooltip />
                <Bar dataKey="study_minutes" name="Study Minutes" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Recent Tasks</h2>
            <Link to="/tasks" className="text-xs font-medium text-blue-600 hover:underline">
              View all
            </Link>
          </div>
          {tasks.length === 0 ? (
            <div className="mt-4">
              <EmptyState
                title="No tasks yet"
                description="Create your first task to track coursework and deadlines."
              />
            </div>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100">
              {tasks.map((task) => (
                <li key={task.id} className="py-2.5 flex items-center justify-between gap-2">
                  <span
                    className={`truncate text-sm ${
                      task.status === "completed"
                        ? "line-through text-slate-400"
                        : "text-slate-800"
                    }`}
                  >
                    {task.title}
                  </span>
                  <span className="shrink-0 rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                    {task.priority}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Goals & Recent Study Sessions */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Active Goals</h2>
            <Link to="/goals" className="text-xs font-medium text-blue-600 hover:underline">
              Manage
            </Link>
          </div>
          {goals.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">No goals created yet.</p>
          ) : (
            <div className="mt-4 space-y-3">
              {goals.slice(0, 4).map((g) => (
                <div key={g.id}>
                  <div className="flex justify-between text-sm">
                    <span className="font-medium text-slate-800">{g.title}</span>
                    <span className="text-slate-500">{g.progress_percentage}%</span>
                  </div>
                  <div className="mt-1.5 h-2 w-full rounded-full bg-slate-100">
                    <div
                      className="h-2 rounded-full bg-blue-600 transition-all"
                      style={{ width: `${g.progress_percentage}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Recent Study Activity</h2>
            <Link to="/study" className="text-xs font-medium text-blue-600 hover:underline">
              View history
            </Link>
          </div>
          {recentSessions.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">No study sessions logged yet.</p>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100">
              {recentSessions.map((s) => (
                <li key={s.id} className="py-2.5 flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-slate-800">{s.subject}</p>
                    <p className="text-xs text-slate-500">
                      {new Date(s.started_at).toLocaleDateString()}
                    </p>
                  </div>
                  <span className="rounded-md bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-700">
                    {s.duration_minutes} min
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
