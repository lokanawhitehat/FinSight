"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ApiRequestError, setCsrfToken } from "@/services/api";
import { confirmPasswordReset } from "@/services/auth";

const resetSchema = z
  .object({
    new_password: z.string().min(12, "Use at least 12 characters.").max(128),
    confirm_password: z.string(),
  })
  .refine((values) => values.new_password === values.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  });

type ResetInput = z.input<typeof resetSchema>;
type ResetValues = z.output<typeof resetSchema>;

function ResetPasswordContent() {
  const token = useSearchParams().get("token") ?? "";
  const queryClient = useQueryClient();
  const form = useForm<ResetInput, undefined, ResetValues>({
    resolver: zodResolver(resetSchema),
    defaultValues: { new_password: "", confirm_password: "" },
  });
  const mutation = useMutation({
    mutationFn: confirmPasswordReset,
    onSuccess: () => {
      setCsrfToken(null);
      queryClient.clear();
    },
  });
  const error =
    mutation.error instanceof ApiRequestError
      ? mutation.error.message
      : mutation.isError
        ? "The password could not be reset. Request a new link."
        : null;

  return (
    <main className="auth-page" id="main-content">
      <section aria-labelledby="reset-password-title" className="auth-card">
        <Link className="auth-brand" href="/login">
          <span aria-hidden="true" className="brand-mark">F</span>
          <span>FinSight</span>
        </Link>
        <div className="auth-intro">
          <span className="auth-eyebrow">ACCOUNT RECOVERY</span>
          <h1 id="reset-password-title">Choose a new password</h1>
          <p>Use a passphrase between 12 and 128 characters.</p>
        </div>
        {mutation.data ? (
          <div className="auth-success" role="status">
            <p>{mutation.data.message}</p>
            <Link className="button button-primary auth-submit" href="/login">
              Continue to sign in
            </Link>
          </div>
        ) : (
          <form
            className="auth-form"
            noValidate
            onSubmit={form.handleSubmit((values) =>
              mutation.mutate({ token, new_password: values.new_password }),
            )}
          >
            <label className="form-field" htmlFor="reset-new-password">
              <span>New password</span>
              <input
                autoComplete="new-password"
                id="reset-new-password"
                type="password"
                aria-invalid={Boolean(form.formState.errors.new_password)}
                {...form.register("new_password")}
              />
              {form.formState.errors.new_password && (
                <span className="field-error" role="alert">
                  {form.formState.errors.new_password.message}
                </span>
              )}
            </label>
            <label className="form-field" htmlFor="reset-confirm-password">
              <span>Confirm new password</span>
              <input
                autoComplete="new-password"
                id="reset-confirm-password"
                type="password"
                aria-invalid={Boolean(form.formState.errors.confirm_password)}
                {...form.register("confirm_password")}
              />
              {form.formState.errors.confirm_password && (
                <span className="field-error" role="alert">
                  {form.formState.errors.confirm_password.message}
                </span>
              )}
            </label>
            {error && <p className="auth-error" role="alert">{error}</p>}
            <button
              className="button button-primary auth-submit"
              disabled={!token || mutation.isPending}
              type="submit"
            >
              {mutation.isPending ? "Updating…" : "Update password"}
            </button>
            {!token && (
              <p className="auth-error" role="alert">
                This link is missing a recovery token.
              </p>
            )}
          </form>
        )}
        <p className="auth-switch">
          <Link href="/forgot-password">Request another reset link</Link>
        </p>
      </section>
    </main>
  );
}

export default function ResetPasswordPage() {
  return (
    <Suspense fallback={<main className="auth-page"><p role="status">Loading…</p></main>}>
      <ResetPasswordContent />
    </Suspense>
  );
}
