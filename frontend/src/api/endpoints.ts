import { apiRequest } from "./client";
import type {
  Goal,
  GoalStatus,
  Habit,
  HabitFrequency,
  Milestone,
  PaginatedResponse,
  PeriodAnalyticsSummary,
  ProductivityTrendsResponse,
  StudySession,
  StudySummary,
  Task,
  TaskPriority,
  TaskStatus,
  TokenPair,
  User,
} from "../types/api";

export const authApi = {
  register: (data: {
    email: string;
    full_name: string;
    password: string;
    timezone: string;
  }) => apiRequest<User>("/auth/register", { method: "POST", body: JSON.stringify(data) }),

  login: (data: { email: string; password: string }) =>
    apiRequest<TokenPair>("/auth/login", { method: "POST", body: JSON.stringify(data) }),

  logout: (refresh_token: string) =>
    apiRequest<void>("/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token }),
    }),
};

export const usersApi = {
  getMe: () => apiRequest<User>("/users/me"),
  updateMe: (data: { full_name?: string; timezone?: string }) =>
    apiRequest<User>("/users/me", { method: "PATCH", body: JSON.stringify(data) }),
  changePassword: (data: { current_password: string; new_password: string }) =>
    apiRequest<void>("/users/me/password", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};

export const tasksApi = {
  list: (params?: {
    page?: number;
    page_size?: number;
    status?: TaskStatus | "";
    priority?: TaskPriority | "";
    search?: string;
    sort_by?: string;
    sort_order?: "asc" | "desc";
  }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.page_size) qs.set("page_size", String(params.page_size));
    if (params?.status) qs.set("status", params.status);
    if (params?.priority) qs.set("priority", params.priority);
    if (params?.search) qs.set("search", params.search);
    if (params?.sort_by) qs.set("sort_by", params.sort_by);
    if (params?.sort_order) qs.set("sort_order", params.sort_order);
    const query = qs.toString();
    return apiRequest<PaginatedResponse<Task>>(`/tasks${query ? `?${query}` : ""}`);
  },

  create: (data: {
    title: string;
    description?: string | null;
    priority: TaskPriority;
    status?: TaskStatus;
    category?: string | null;
    due_date?: string | null;
  }) => apiRequest<Task>("/tasks", { method: "POST", body: JSON.stringify(data) }),

  update: (
    id: string,
    data: Partial<{
      title: string;
      description: string | null;
      priority: TaskPriority;
      status: TaskStatus;
      category: string | null;
      due_date: string | null;
    }>
  ) => apiRequest<Task>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(data) }),

  remove: (id: string) => apiRequest<void>(`/tasks/${id}`, { method: "DELETE" }),
};

export const studyApi = {
  list: (params?: { page?: number; page_size?: number; subject?: string }) => {
    const qs = new URLSearchParams();
    if (params?.page) qs.set("page", String(params.page));
    if (params?.page_size) qs.set("page_size", String(params.page_size));
    if (params?.subject) qs.set("subject", params.subject);
    const query = qs.toString();
    return apiRequest<PaginatedResponse<StudySession>>(
      `/study-sessions${query ? `?${query}` : ""}`
    );
  },

  summary: (params?: { subject?: string }) => {
    const qs = new URLSearchParams();
    if (params?.subject) qs.set("subject", params.subject);
    const query = qs.toString();
    return apiRequest<StudySummary>(`/study-sessions/summary${query ? `?${query}` : ""}`);
  },

  create: (data: {
    subject: string;
    notes?: string | null;
    started_at: string;
    ended_at?: string | null;
    duration_minutes?: number;
  }) =>
    apiRequest<StudySession>("/study-sessions", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  remove: (id: string) => apiRequest<void>(`/study-sessions/${id}`, { method: "DELETE" }),
};

export const habitsApi = {
  list: () => apiRequest<Habit[]>("/habits"),

  create: (data: {
    title: string;
    description?: string | null;
    frequency_type: HabitFrequency;
    target_days?: number[] | null;
    target_per_week?: number;
  }) => apiRequest<Habit>("/habits", { method: "POST", body: JSON.stringify(data) }),

  remove: (id: string) => apiRequest<void>(`/habits/${id}`, { method: "DELETE" }),

  complete: (id: string, completed_date?: string) =>
    apiRequest(`/habits/${id}/completions`, {
      method: "POST",
      body: JSON.stringify(completed_date ? { completed_date } : {}),
    }),

  uncomplete: (id: string, completed_date: string) =>
    apiRequest<void>(`/habits/${id}/completions/${completed_date}`, {
      method: "DELETE",
    }),
};

export const goalsApi = {
  list: () => apiRequest<Goal[]>("/goals"),

  create: (data: {
    title: string;
    description?: string | null;
    target_date?: string | null;
    status?: GoalStatus;
  }) => apiRequest<Goal>("/goals", { method: "POST", body: JSON.stringify(data) }),

  update: (
    id: string,
    data: Partial<{
      title: string;
      description: string | null;
      target_date: string | null;
      status: GoalStatus;
    }>
  ) => apiRequest<Goal>(`/goals/${id}`, { method: "PATCH", body: JSON.stringify(data) }),

  remove: (id: string) => apiRequest<void>(`/goals/${id}`, { method: "DELETE" }),

  addMilestone: (goalId: string, data: { title: string; position?: number }) =>
    apiRequest<Milestone>(`/goals/${goalId}/milestones`, {
      method: "POST",
      body: JSON.stringify(data),
    }),

  toggleMilestone: (goalId: string, milestoneId: string, is_completed: boolean) =>
    apiRequest<Milestone>(`/goals/${goalId}/milestones/${milestoneId}`, {
      method: "PATCH",
      body: JSON.stringify({ is_completed }),
    }),

  removeMilestone: (goalId: string, milestoneId: string) =>
    apiRequest<void>(`/goals/${goalId}/milestones/${milestoneId}`, {
      method: "DELETE",
    }),
};

export const analyticsApi = {
  daily: () => apiRequest<PeriodAnalyticsSummary>("/analytics/daily"),
  weekly: () => apiRequest<PeriodAnalyticsSummary>("/analytics/weekly"),
  monthly: () => apiRequest<PeriodAnalyticsSummary>("/analytics/monthly"),
  trends: (days = 14) => apiRequest<ProductivityTrendsResponse>(`/analytics/trends?days=${days}`),
};
