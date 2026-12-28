import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { analyticsApi } from "../api/endpoints";
import { ErrorState, LoadingState } from "../components/States";

export function AnalyticsPage() {
  const [days, setDays] = useState(14);

  const dailyQuery = useQuery({ queryKey: ["analytics", "daily"], queryFn: analyticsApi.daily });
  const weeklyQuery = useQuery({ queryKey: ["analytics", "weekly"], queryFn: analyticsApi.weekly });
  const monthlyQuery = useQuery({ queryKey: ["analytics", "monthly"], queryFn: analyticsApi.monthly });
  const trendsQuery = useQuery({
    queryKey: ["analytics", "trends", days],
    queryFn: () => analyticsApi.trends(days),
  });

  if (dailyQuery.isLoading || weeklyQuery.isLoading || monthlyQuery.isLoading) {
    return <LoadingState label="Computing productivity analytics..." />;
  }

  if (dailyQuery.isError || weeklyQuery.isError || monthlyQuery.isError) {
    return <ErrorState onRetry={() => void dailyQuery.refetch()} />;
  }

  const periods = [
    { label: "Daily (Today)", data: dailyQuery.data },
    { label: "Weekly (7 Days)", data: weeklyQuery.data },
    { label: "Monthly (30 Days)", data: monthlyQuery.data },
  ];

  const points = trendsQuery.data?.points ?? [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Analytics</h1>
          <p className="text-sm text-slate-500">
            Real-time metrics calculated from your persisted records.
          </p>
        </div>
        <select
          value={days}
          onChange={(e) => setDays(Number(e.target.value))}
          aria-label="Trend window"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value={7}>Last 7 days</option>
          <option value={14}>Last 14 days</option>
          <option value={30}>Last 30 days</option>
        </select>
      </div>

      {/* Period Comparison Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {periods.map(({ label, data }) => (
          <div key={label} className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
            <h2 className="text-sm font-semibold text-slate-900">{label}</h2>
            <dl className="space-y-2 text-sm">
              <div className="flex justify-between">
                <dt className="text-slate-500">Study Hours</dt>
                <dd className="font-medium text-slate-900">{data?.study_hours ?? 0} hrs</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Tasks Completed</dt>
                <dd className="font-medium text-slate-900">
                  {data?.tasks_completed ?? 0} ({data?.task_completion_rate ?? 0}%)
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Habit Completions</dt>
                <dd className="font-medium text-slate-900">
                  {data?.habit_completions ?? 0} ({data?.habit_consistency_rate ?? 0}%)
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Avg Goal Progress</dt>
                <dd className="font-medium text-slate-900">{data?.average_goal_progress ?? 0}%</dd>
              </div>
            </dl>
          </div>
        ))}
      </div>

      {/* Trends Chart */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">Productivity Trends</h2>
        <p className="text-xs text-slate-500">
          Daily study minutes, tasks completed, and habit completions
        </p>
        <div className="mt-4 h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={points}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748b" }} />
              <YAxis tick={{ fontSize: 11, fill: "#64748b" }} />
              <Tooltip />
              <Legend />
              <Line
                type="monotone"
                dataKey="study_minutes"
                name="Study Minutes"
                stroke="#2563eb"
                strokeWidth={2}
                dot={false}
              />
              <Line
                type="monotone"
                dataKey="tasks_completed"
                name="Tasks Completed"
                stroke="#0ea5e9"
                strokeWidth={2}
              />
              <Line
                type="monotone"
                dataKey="habit_completions"
                name="Habit Completions"
                stroke="#10b981"
                strokeWidth={2}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
