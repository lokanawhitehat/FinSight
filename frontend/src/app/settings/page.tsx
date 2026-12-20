"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Check, Eye, EyeOff, Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import Link from "next/link";
import ApiStatusBadge from "@/components/ui/ApiStatusBadge";
import { Card, CardHeading } from "@/components/ui/Card";
import PageHeader from "@/components/layout/PageHeader";
import { useTheme } from "@/components/layout/ThemeContext";
import { useCurrentSession } from "@/hooks/use-auth";
import { ApiRequestError } from "@/services/api";
import {
  changePassword,
  CURRENT_USER_QUERY_KEY,
  updateCurrentProfile,
} from "@/services/auth";

const profileSchema = z.object({
  email: z.string().trim().email("Enter a valid email address."),
  display_name: z.string().trim().max(80, "Use 80 characters or fewer."),
});

const passwordSchema = z
  .object({
    current_password: z.string().min(1, "Enter your current password."),
    new_password: z
      .string()
      .min(12, "Use at least 12 characters.")
      .max(128, "Use 128 characters or fewer."),
    confirm_password: z.string(),
  })
  .refine((values) => values.new_password === values.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  })
  .refine((values) => values.current_password !== values.new_password, {
    message: "Choose a password different from your current one.",
    path: ["new_password"],
  })
  .transform((values) => ({
    current_password: values.current_password,
    new_password: values.new_password,
  }));

type ProfileValues = z.output<typeof profileSchema>;
type PasswordInput = z.input<typeof passwordSchema>;
type PasswordValues = z.output<typeof passwordSchema>;

export default function SettingsPage() {
  const { theme, toggleTheme } = useTheme();
  const sessionQuery = useCurrentSession();
  const session = sessionQuery.data;
  const queryClient = useQueryClient();
  const [profileMessage, setProfileMessage] = useState<string | null>(null);
  const [passwordMessage, setPasswordMessage] = useState<string | null>(null);
  const [passwordVisible, setPasswordVisible] = useState(false);

  const profileForm = useForm<ProfileValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      email: session?.user.email ?? "",
      display_name: session?.user.display_name ?? "",
    },
  });
  const passwordForm = useForm<PasswordInput, undefined, PasswordValues>({
    resolver: zodResolver(passwordSchema),
    defaultValues: {
      current_password: "",
      new_password: "",
      confirm_password: "",
    },
  });
  const profileMutation = useMutation({
    mutationFn: updateCurrentProfile,
    onSuccess: (updatedSession) => {
      queryClient.setQueryData(CURRENT_USER_QUERY_KEY, updatedSession);
      setProfileMessage(
        updatedSession.user.email_verified
          ? "Your profile has been updated."
          : "Your email changed. Verify the new address to sign in again.",
      );
    },
    onError: () => setProfileMessage(null),
  });
  const passwordMutation = useMutation({
    mutationFn: changePassword,
    onSuccess: (updatedSession) => {
      queryClient.setQueryData(CURRENT_USER_QUERY_KEY, updatedSession);
      passwordForm.reset();
      setPasswordMessage("Your password has been changed. Other sessions were signed out.");
    },
    onError: () => setPasswordMessage(null),
  });

  useEffect(() => {
    if (!session) return;
    profileForm.reset({
      email: session.user.email,
      display_name: session.user.display_name ?? "",
    });
  }, [profileForm, session]);

  if (!session) return null;

  const profileError =
    profileMutation.error instanceof ApiRequestError
      ? profileMutation.error.message
      : profileMutation.isError
        ? "Your profile could not be updated."
        : null;
  const passwordError =
    passwordMutation.error instanceof ApiRequestError
      ? passwordMutation.error.message
      : passwordMutation.isError
        ? "Your password could not be changed."
        : null;

  return (
    <div className="page-stack">
      <PageHeader
        description="Manage your account, security and workspace appearance."
        title="Settings"
      />
      <Card className="settings-card">
        <CardHeading
          description="Update the account details associated with your financial workspace."
          title="Profile"
        />
        <form
          className="auth-form settings-form"
          noValidate
          onSubmit={profileForm.handleSubmit((values) => {
            setProfileMessage(null);
            profileMutation.mutate({
              email: values.email,
              display_name: values.display_name || null,
            });
          })}
        >
          <label className="form-field" htmlFor="profile-display-name">
            <span>Display name</span>
            <input
              autoComplete="name"
              id="profile-display-name"
              maxLength={80}
              {...profileForm.register("display_name")}
            />
            {profileForm.formState.errors.display_name && (
              <span className="field-error" role="alert">
                {profileForm.formState.errors.display_name.message}
              </span>
            )}
          </label>
          <label className="form-field" htmlFor="profile-email">
            <span>Email address</span>
            <input
              autoComplete="email"
              id="profile-email"
              type="email"
              aria-invalid={Boolean(profileForm.formState.errors.email)}
              {...profileForm.register("email")}
            />
            {profileForm.formState.errors.email && (
              <span className="field-error" role="alert">
                {profileForm.formState.errors.email.message}
              </span>
            )}
          </label>
          <p className="field-hint">
            Email status: {session.user.email_verified ? "verified" : "not verified"}
            {!session.user.email_verified && (
              <>
                {" · "}
                <Link href="/verify-email">Request a verification email</Link>
              </>
            )}
          </p>
          {profileError && <p className="auth-error" role="alert">{profileError}</p>}
          {profileMessage && <p className="auth-success-message" role="status">{profileMessage}</p>}
          <button
            className="button button-primary settings-submit"
            disabled={profileMutation.isPending}
            type="submit"
          >
            {profileMutation.isPending ? "Saving…" : "Save profile"}
          </button>
        </form>
      </Card>

      <Card className="settings-card">
        <CardHeading
          description="Use a passphrase of 12 to 128 characters. Changing it signs out other active sessions."
          title="Change password"
        />
        <form
          className="auth-form settings-form"
          noValidate
          onSubmit={passwordForm.handleSubmit((values) => {
            setPasswordMessage(null);
            passwordMutation.mutate(values);
          })}
        >
          <label className="form-field" htmlFor="current-password">
            <span>Current password</span>
            <input
              autoComplete="current-password"
              id="current-password"
              type={passwordVisible ? "text" : "password"}
              {...passwordForm.register("current_password")}
            />
            {passwordForm.formState.errors.current_password && (
              <span className="field-error" role="alert">
                {passwordForm.formState.errors.current_password.message}
              </span>
            )}
          </label>
          <label className="form-field" htmlFor="new-password">
            <span>New password</span>
            <span className="password-input-wrap">
              <input
                autoComplete="new-password"
                id="new-password"
                type={passwordVisible ? "text" : "password"}
                {...passwordForm.register("new_password")}
              />
              <button
                aria-label={passwordVisible ? "Hide password" : "Show password"}
                className="password-visibility"
                onClick={() => setPasswordVisible((visible) => !visible)}
                type="button"
              >
                {passwordVisible ? (
                  <EyeOff aria-hidden="true" size={17} />
                ) : (
                  <Eye aria-hidden="true" size={17} />
                )}
              </button>
            </span>
            {passwordForm.formState.errors.new_password && (
              <span className="field-error" role="alert">
                {passwordForm.formState.errors.new_password.message}
              </span>
            )}
          </label>
          <label className="form-field" htmlFor="confirm-new-password">
            <span>Confirm new password</span>
            <input
              autoComplete="new-password"
              id="confirm-new-password"
              type={passwordVisible ? "text" : "password"}
              {...passwordForm.register("confirm_password")}
            />
            {passwordForm.formState.errors.confirm_password && (
              <span className="field-error" role="alert">
                {passwordForm.formState.errors.confirm_password.message}
              </span>
            )}
          </label>
          {passwordError && <p className="auth-error" role="alert">{passwordError}</p>}
          {passwordMessage && <p className="auth-success-message" role="status">{passwordMessage}</p>}
          <button
            className="button button-primary settings-submit"
            disabled={passwordMutation.isPending}
            type="submit"
          >
            {passwordMutation.isPending ? "Changing…" : "Change password"}
          </button>
        </form>
      </Card>

      <Card className="settings-card">
        <CardHeading
          description="Choose a comfortable theme for your dashboard."
          title="Appearance"
        />
        <div className="theme-options" role="group" aria-label="Color theme">
          <button
            aria-pressed={theme === "light"}
            className={`theme-option${theme === "light" ? " theme-option-selected" : ""}`}
            onClick={() => theme !== "light" && toggleTheme()}
            type="button"
          >
            <span className="theme-preview theme-preview-light">
              <Sun aria-hidden="true" size={18} />
            </span>
            <span>
              <strong>Light</strong>
              <small>Bright and clear</small>
            </span>
            {theme === "light" && <Check aria-label="Selected" size={17} />}
          </button>
          <button
            aria-pressed={theme === "dark"}
            className={`theme-option${theme === "dark" ? " theme-option-selected" : ""}`}
            onClick={() => theme !== "dark" && toggleTheme()}
            type="button"
          >
            <span className="theme-preview theme-preview-dark">
              <Moon aria-hidden="true" size={18} />
            </span>
            <span>
              <strong>Dark</strong>
              <small>Low-light friendly</small>
            </span>
            {theme === "dark" && <Check aria-label="Selected" size={17} />}
          </button>
        </div>
      </Card>
      <Card className="settings-card">
        <CardHeading
          description="Financial records are served by the authenticated local API."
          title="Data source"
        />
        <div className="settings-row">
          <div>
            <strong>PostgreSQL connection</strong>
            <p>Your dashboard data is retrieved from your account&apos;s database records.</p>
          </div>
          <ApiStatusBadge />
        </div>
      </Card>
    </div>
  );
}
