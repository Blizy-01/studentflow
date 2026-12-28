import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { usersApi } from "../api/endpoints";
import { ApiError } from "../api/client";
import { useToast } from "../components/ToastContext";
import { useAuth } from "../features/auth/AuthContext";

const profileSchema = z.object({
  full_name: z.string().min(2, "Full name must be at least 2 characters.").max(120),
  timezone: z.string().min(1, "Timezone is required."),
});

const passwordSchema = z.object({
  current_password: z.string().min(1, "Current password is required."),
  new_password: z
    .string()
    .min(8, "Password must be at least 8 characters.")
    .regex(/[A-Z]/, "Must include an uppercase letter.")
    .regex(/[a-z]/, "Must include a lowercase letter.")
    .regex(/\d/, "Must include a number."),
});

type ProfileFormValues = z.infer<typeof profileSchema>;
type PasswordFormValues = z.infer<typeof passwordSchema>;

const TIMEZONES = [
  "UTC",
  "America/New_York",
  "America/Chicago",
  "America/Denver",
  "America/Los_Angeles",
  "Europe/London",
  "Europe/Berlin",
  "Africa/Lagos",
  "Asia/Tokyo",
  "Asia/Kolkata",
];

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const { showToast } = useToast();

  const tzOptions =
    user?.timezone && !TIMEZONES.includes(user.timezone)
      ? [user.timezone, ...TIMEZONES]
      : TIMEZONES;

  const profileForm = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      full_name: user?.full_name ?? "",
      timezone: user?.timezone ?? "UTC",
    },
  });

  const passwordForm = useForm<PasswordFormValues>({
    resolver: zodResolver(passwordSchema),
  });

  const onSaveProfile = async (values: ProfileFormValues) => {
    try {
      await usersApi.updateMe(values);
      await refreshUser();
      showToast("Profile updated.");
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : "Failed to update profile.", "error");
    }
  };

  const onChangePassword = async (values: PasswordFormValues) => {
    try {
      await usersApi.changePassword(values);
      passwordForm.reset({ current_password: "", new_password: "" });
      showToast("Password changed successfully.");
    } catch (err) {
      showToast(err instanceof ApiError ? err.message : "Failed to change password.", "error");
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Profile & Settings</h1>
        <p className="text-sm text-slate-500">Manage your account details and timezone preference.</p>
      </div>

      {/* Profile Form */}
      <form
        onSubmit={profileForm.handleSubmit(onSaveProfile)}
        className="rounded-xl border border-slate-200 bg-white p-6 space-y-4"
      >
        <h2 className="text-sm font-semibold text-slate-900">Account Details</h2>

        <div>
          <label className="block text-sm font-medium text-slate-700">Email</label>
          <input
            type="email"
            value={user?.email ?? ""}
            disabled
            className="mt-1 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-500"
          />
        </div>

        <div>
          <label htmlFor="full_name" className="block text-sm font-medium text-slate-700">
            Full Name
          </label>
          <input
            id="full_name"
            type="text"
            {...profileForm.register("full_name")}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
          />
          {profileForm.formState.errors.full_name && (
            <p className="mt-1 text-xs text-red-600">
              {profileForm.formState.errors.full_name.message}
            </p>
          )}
        </div>

        <div>
          <label htmlFor="timezone" className="block text-sm font-medium text-slate-700">
            Preferred Timezone
          </label>
          <select
            id="timezone"
            {...profileForm.register("timezone")}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
          >
            {tzOptions.map((tz) => (
              <option key={tz} value={tz}>
                {tz}
              </option>
            ))}
          </select>
        </div>

        <button
          type="submit"
          disabled={profileForm.formState.isSubmitting}
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {profileForm.formState.isSubmitting ? "Saving..." : "Save Profile"}
        </button>
      </form>

      {/* Password Form */}
      <form
        onSubmit={passwordForm.handleSubmit(onChangePassword)}
        className="rounded-xl border border-slate-200 bg-white p-6 space-y-4"
      >
        <h2 className="text-sm font-semibold text-slate-900">Change Password</h2>

        <div>
          <label htmlFor="current_password" className="block text-sm font-medium text-slate-700">
            Current Password
          </label>
          <input
            id="current_password"
            type="password"
            {...passwordForm.register("current_password")}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
          />
          {passwordForm.formState.errors.current_password && (
            <p className="mt-1 text-xs text-red-600">
              {passwordForm.formState.errors.current_password.message}
            </p>
          )}
        </div>

        <div>
          <label htmlFor="new_password" className="block text-sm font-medium text-slate-700">
            New Password
          </label>
          <input
            id="new_password"
            type="password"
            {...passwordForm.register("new_password")}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
          />
          {passwordForm.formState.errors.new_password && (
            <p className="mt-1 text-xs text-red-600">
              {passwordForm.formState.errors.new_password.message}
            </p>
          )}
        </div>

        <button
          type="submit"
          disabled={passwordForm.formState.isSubmitting}
          className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
        >
          {passwordForm.formState.isSubmitting ? "Updating..." : "Update Password"}
        </button>
      </form>
    </div>
  );
}
