"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef } from "react";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ApiRequestError } from "@/services/api";
import {
  requestEmailVerification,
  verifyEmail,
} from "@/services/auth";

const emailSchema = z.object({
  email: z.string().trim().email("Enter a valid email address."),
});

type EmailValues = z.infer<typeof emailSchema>;

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token");
  const lastAttemptedToken = useRef<string | null>(null);
  const verifyMutation = useMutation({ mutationFn: verifyEmail });
  const runVerification = verifyMutation.mutate;
  const resendMutation = useMutation({ mutationFn: requestEmailVerification });
  const form = useForm<EmailValues>({
    resolver: zodResolver(emailSchema),
    defaultValues: { email: "" },
  });

  useEffect(() => {
    if (token && lastAttemptedToken.current !== token) {
      lastAttemptedToken.current = token;
      runVerification(token);
    }
  }, [token, runVerification]);

  const verifyError =
    verifyMutation.error instanceof ApiRequestError
      ? verifyMutation.error.message
      : verifyMutation.isError
        ? "This verification link could not be used."
        : null;
  const resendError =
    resendMutation.error instanceof ApiRequestError
      ? resendMutation.error.message
      : resendMutation.isError
        ? "The request could not be completed. Try again."
        : null;

  return (
    <main className="auth-page" id="main-content">
      <section aria-labelledby="verify-email-title" className="auth-card">
        <Link className="auth-brand" href="/login">
          <span aria-hidden="true" className="brand-mark">F</span>
          <span>FinSight</span>
        </Link>
        <div className="auth-intro">
          <span className="auth-eyebrow">ACCOUNT SECURITY</span>
          <h1 id="verify-email-title">Verify your email</h1>
          <p>Verification links expire and can only be used once.</p>
        </div>
        {token && verifyMutation.isPending && (
          <p role="status">Verifying your email address…</p>
        )}
        {verifyMutation.data && (
          <p className="auth-success-message" role="status">
            {verifyMutation.data.message}
          </p>
        )}
        {verifyError && <p className="auth-error" role="alert">{verifyError}</p>}
        {!token && (
          <form
            className="auth-form"
            noValidate
            onSubmit={form.handleSubmit(({ email }) =>
              resendMutation.mutate(email),
            )}
          >
            <label className="form-field" htmlFor="verification-email">
              <span>Email address</span>
              <input
                autoComplete="email"
                id="verification-email"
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
            {resendError && <p className="auth-error" role="alert">{resendError}</p>}
            {resendMutation.data && (
              <p className="auth-success-message" role="status">
                {resendMutation.data.message}
              </p>
            )}
            <button
              className="button button-primary auth-submit"
              disabled={resendMutation.isPending}
              type="submit"
            >
              {resendMutation.isPending ? "Sending…" : "Send verification email"}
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

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={<main className="auth-page"><p role="status">Loading…</p></main>}>
      <VerifyEmailContent />
    </Suspense>
  );
}
