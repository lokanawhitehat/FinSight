"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, WalletCards } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { ApiRequestError } from "@/services/api";
import { registerAccount } from "@/services/auth";

const registrationSchema = z
  .object({
    display_name: z.string().trim().max(80, "Use 80 characters or fewer."),
    email: z.string().trim().email("Enter a valid email address."),
    password: z
      .string()
      .min(12, "Use at least 12 characters.")
      .max(128, "Use 128 characters or fewer."),
    confirm_password: z.string(),
  })
  .refine((values) => values.password === values.confirm_password, {
    message: "Passwords do not match.",
    path: ["confirm_password"],
  })
  .transform((values) => ({
    email: values.email,
    password: values.password,
    display_name: values.display_name || undefined,
  }));

type RegistrationInput = z.input<typeof registrationSchema>;
type RegistrationValues = z.output<typeof registrationSchema>;

export default function RegisterPage() {
  const [passwordVisible, setPasswordVisible] = useState(false);
  const form = useForm<RegistrationInput, undefined, RegistrationValues>({
    resolver: zodResolver(registrationSchema),
    defaultValues: {
      display_name: "",
      email: "",
      password: "",
      confirm_password: "",
    },
  });
  const mutation = useMutation({ mutationFn: registerAccount });
  const successMessage = mutation.data?.message;
  const serverError =
    mutation.error instanceof ApiRequestError
      ? mutation.error.message
      : mutation.isError
        ? "Account registration could not be completed. Try again."
        : null;

  function submit(values: RegistrationValues) {
    mutation.mutate(values);
  }

  return (
    <main className="auth-page" id="main-content">
      <section aria-labelledby="register-title" className="auth-card">
        <Link aria-label="FinSight home" className="auth-brand" href="/login">
          <span className="brand-mark">
            <WalletCards aria-hidden="true" size={21} />
          </span>
          <span>FinSight</span>
        </Link>
        <div className="auth-intro">
          <span className="auth-eyebrow">A PRIVATE VIEW OF YOUR FINANCES</span>
          <h1 id="register-title">Create your account</h1>
          <p>Start with a secure account and an empty financial workspace.</p>
        </div>
        {successMessage ? (
          <div className="auth-success" role="status">
            <p>{successMessage}</p>
            <Link className="auth-switch" href="/verify-email">
              Resend a verification email
            </Link>
            <Link className="button button-primary auth-submit" href="/login">
              Continue to sign in
            </Link>
          </div>
        ) : (
          <form
            className="auth-form"
            noValidate
            onSubmit={form.handleSubmit(submit)}
          >
            <label className="form-field" htmlFor="register-display-name">
              <span>Name <small>(optional)</small></span>
              <input
                autoComplete="name"
                id="register-display-name"
                maxLength={80}
                {...form.register("display_name")}
              />
              {form.formState.errors.display_name && (
                <span className="field-error" role="alert">
                  {form.formState.errors.display_name.message}
                </span>
              )}
            </label>
            <label className="form-field" htmlFor="register-email">
              <span>Email address</span>
              <input
                autoComplete="email"
                id="register-email"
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
            <label className="form-field" htmlFor="register-password">
              <span>Password</span>
              <span className="password-input-wrap">
                <input
                  autoComplete="new-password"
                  id="register-password"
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
              <small className="field-hint">Use 12 to 128 characters.</small>
              {form.formState.errors.password && (
                <span className="field-error" role="alert">
                  {form.formState.errors.password.message}
                </span>
              )}
            </label>
            <label className="form-field" htmlFor="register-confirm-password">
              <span>Confirm password</span>
              <input
                autoComplete="new-password"
                id="register-confirm-password"
                type={passwordVisible ? "text" : "password"}
                aria-invalid={Boolean(form.formState.errors.confirm_password)}
                {...form.register("confirm_password")}
              />
              {form.formState.errors.confirm_password && (
                <span className="field-error" role="alert">
                  {form.formState.errors.confirm_password.message}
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
              {mutation.isPending ? "Creating account…" : "Create account"}
            </button>
          </form>
        )}
        {!successMessage && (
          <p className="auth-switch">
            Already have an account? <Link href="/login">Sign in</Link>
          </p>
        )}
      </section>
    </main>
  );
}
