"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, WalletCards } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ApiRequestError } from "@/services/api";
import { CURRENT_USER_QUERY_KEY, login } from "@/services/auth";
import type { AuthSession } from "@/types/auth";

const loginSchema = z.object({
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(1, "Enter your password.").max(128),
});

type LoginValues = z.input<typeof loginSchema>;

export default function LoginPage() {
  const [passwordVisible, setPasswordVisible] = useState(false);
  const router = useRouter();
  const queryClient = useQueryClient();
  const form = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  });
  const mutation = useMutation({
    mutationFn: login,
    onSuccess: (session: AuthSession) => {
      queryClient.clear();
      queryClient.setQueryData(CURRENT_USER_QUERY_KEY, session);
      router.replace("/dashboard");
    },
  });

  function submit(values: LoginValues) {
    mutation.mutate(values);
  }

  const serverError =
    mutation.error instanceof ApiRequestError
      ? mutation.error.message
      : mutation.isError
        ? "Sign in could not be completed. Try again."
        : null;

  return (
    <main className="auth-page" id="main-content">
      <section aria-labelledby="login-title" className="auth-card">
        <Link aria-label="FinSight home" className="auth-brand" href="/login">
          <span className="brand-mark">
            <WalletCards aria-hidden="true" size={21} />
          </span>
          <span>FinSight</span>
        </Link>
        <div className="auth-intro">
          <span className="auth-eyebrow">YOUR PRIVATE FINANCIAL WORKSPACE</span>
          <h1 id="login-title">Welcome back</h1>
          <p>Sign in to review your financial activity and goals.</p>
        </div>
        <form
          className="auth-form"
          noValidate
          onSubmit={form.handleSubmit(submit)}
        >
          <label className="form-field" htmlFor="login-email">
            <span>Email address</span>
            <input
              autoComplete="email"
              id="login-email"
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
          <label className="form-field" htmlFor="login-password">
            <span>Password</span>
            <span className="password-input-wrap">
              <input
                autoComplete="current-password"
                id="login-password"
                type={passwordVisible ? "text" : "password"}
                aria-invalid={Boolean(form.formState.errors.password)}
                {...form.register("password")}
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
            {form.formState.errors.password && (
              <span className="field-error" role="alert">
                {form.formState.errors.password.message}
              </span>
            )}
          </label>
          {serverError && (
            <p className="auth-error" role="alert">
              {serverError}
            </p>
          )}
          <button
            className="button button-primary auth-submit"
            disabled={mutation.isPending}
            type="submit"
          >
            {mutation.isPending ? "Signing in…" : "Sign in"}
          </button>
        </form>
        <p className="auth-switch">
          New to FinSight? <Link href="/register">Create an account</Link>
        </p>
        <p className="auth-switch">
          <Link href="/forgot-password">Forgot password?</Link>
          {" · "}
          <Link href="/verify-email">Resend verification</Link>
        </p>
        <p className="auth-footnote">
          Your financial information is private to your account.
        </p>
      </section>
    </main>
  );
}
