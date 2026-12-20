"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ApiRequestError } from "@/services/api";
import { requestPasswordReset } from "@/services/auth";

const requestSchema = z.object({
  email: z.string().trim().email("Enter a valid email address."),
});

type RequestValues = z.infer<typeof requestSchema>;

export default function ForgotPasswordPage() {
  const form = useForm<RequestValues>({
    resolver: zodResolver(requestSchema),
    defaultValues: { email: "" },
  });
  const mutation = useMutation({ mutationFn: requestPasswordReset });
  const error =
    mutation.error instanceof ApiRequestError
      ? mutation.error.message
      : mutation.isError
        ? "The request could not be completed. Try again."
        : null;

  return (
    <main className="auth-page" id="main-content">
      <section aria-labelledby="forgot-password-title" className="auth-card">
        <Link className="auth-brand" href="/login">
          <span aria-hidden="true" className="brand-mark">F</span>
          <span>FinSight</span>
        </Link>
        <div className="auth-intro">
          <span className="auth-eyebrow">ACCOUNT RECOVERY</span>
          <h1 id="forgot-password-title">Reset your password</h1>
          <p>We will email a single-use link if the account can be recovered.</p>
        </div>
        {mutation.data ? (
          <p className="auth-success-message" role="status">
            {mutation.data.message}
          </p>
        ) : (
          <form
            className="auth-form"
            noValidate
            onSubmit={form.handleSubmit(({ email }) => mutation.mutate(email))}
          >
            <label className="form-field" htmlFor="recovery-email">
              <span>Email address</span>
              <input
                autoComplete="email"
                id="recovery-email"
                type="email"
                aria-invalid={Boolean(form.formState.errors.email)}
                {...form.register("email")}
              />
              {form.formState.errors.email && (
                <span className="field-error" role="alert">
                  {form.formState.errors.email.message}
                </span>
              )}
            </label>
            {error && <p className="auth-error" role="alert">{error}</p>}
            <button
              className="button button-primary auth-submit"
              disabled={mutation.isPending}
              type="submit"
            >
              {mutation.isPending ? "Sending…" : "Send reset link"}
            </button>
          </form>
        )}
        <p className="auth-switch">
          <Link href="/login">Return to sign in</Link>
        </p>
      </section>
    </main>
  );
}
