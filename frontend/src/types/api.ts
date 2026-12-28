export interface ApiErrorPayload {
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  timezone: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export type TaskPriority = "low" | "medium" | "high" | "urgent";
export type TaskStatus = "todo" | "in_progress" | "completed" | "archived";

export interface Task {
  id: string;
  owner_id: string;
  title: string;
  description: string | null;
  priority: TaskPriority;
  status: TaskStatus;
  category: string | null;
  due_date: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface StudySession {
  id: string;
  owner_id: string;
  subject: string;
  notes: string | null;
  started_at: string;
  ended_at: string | null;
  duration_minutes: number;
  created_at: string;
  updated_at: string;
}

export interface StudySummary {
  total_minutes: number;
  total_hours: number;
  total_sessions: number;
  daily: { date: string; total_minutes: number; session_count: number }[];
  weekly: { week_start: string; total_minutes: number; session_count: number }[];
}

export type HabitFrequency = "daily" | "weekly" | "custom_days";

export interface HabitMetrics {
  current_streak: number;
  longest_streak: number;
  consistency_percentage: number;
  total_completions: number;
  completed_today: boolean;
}

export interface Habit {
  id: string;
  owner_id: string;
  title: string;
  description: string | null;
  frequency_type: HabitFrequency;
  target_days: number[] | null;
  target_per_week: number;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  metrics: HabitMetrics;
}

export type GoalStatus = "not_started" | "in_progress" | "completed" | "abandoned";

export interface Milestone {
  id: string;
  goal_id: string;
  title: string;
  is_completed: boolean;
  completed_at: string | null;
  position: number;
  created_at: string;
  updated_at: string;
}

export interface Goal {
  id: string;
  owner_id: string;
  title: string;
  description: string | null;
  target_date: string | null;
  status: GoalStatus;
  created_at: string;
  updated_at: string;
  milestones: Milestone[];
  total_milestones: number;
  completed_milestones: number;
  progress_percentage: number;
}

export interface PeriodAnalyticsSummary {
  period: string;
  start_date: string;
  end_date: string;
  timezone: string;
  study_minutes: number;
  study_hours: number;
  study_sessions_count: number;
  tasks_created: number;
  tasks_completed: number;
  task_completion_rate: number;
  habit_completions: number;
  habit_consistency_rate: number;
  active_goals: number;
  completed_goals: number;
  average_goal_progress: number;
}

export interface ProductivityTrendPoint {
  date: string;
  study_minutes: number;
  tasks_completed: number;
  habit_completions: number;
}

export interface ProductivityTrendsResponse {
  start_date: string;
  end_date: string;
  timezone: string;
  points: ProductivityTrendPoint[];
}
