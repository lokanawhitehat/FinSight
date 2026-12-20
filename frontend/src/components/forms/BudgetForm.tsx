"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import Button from "@/components/ui/Button";
import { EXPENSE_CATEGORIES } from "@/types/api";
import type { BudgetResponse } from "@/types/api";
import type { BudgetWrite } from "@/services/management";

const MAX_AMOUNT_CENTS = 2_147_483_647;

function amountToCents(value: string): number {
  const [whole, fraction = ""] = value.split(".");
  return Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
}

const budgetFormSchema = z
  .object({
    category: z.enum(EXPENSE_CATEGORIES),
    amount: z
      .string()
      .regex(/^\d+(?:\.\d{1,2})?$/, "Enter an amount with up to two decimal places.")
      .refine((value) => {
        const cents = amountToCents(value);
        return Number.isSafeInteger(cents) && cents >= 0 && cents <= MAX_AMOUNT_CENTS;
      }, "Enter a non-negative amount within the supported range."),
    period: z.string().regex(/^\d{4}-(0[1-9]|1[0-2])$/, "Choose a budget month."),
  })
  .transform(({ amount, period, ...values }) => ({
    ...values,
    amount_cents: amountToCents(amount),
    period_start: `${period}-01`,
  }));

type BudgetFormInput = z.input<typeof budgetFormSchema>;

export default function BudgetForm({
  initial,
  period,
  isSubmitting = false,
  submitError,
  onCancel,
  onSubmit,
}: {
  initial?: BudgetResponse;
  period: string;
  isSubmitting?: boolean;
  submitError?: string | null;
  onCancel: () => void;
  onSubmit: (values: BudgetWrite) => Promise<void>;
}) {
  const form = useForm<BudgetFormInput, undefined, BudgetWrite>({
    resolver: zodResolver(budgetFormSchema),
    defaultValues: {
      category: initial?.category ?? "Housing",
      amount: initial ? (initial.amount_cents / 100).toFixed(2) : "",
      period: initial?.period_start.slice(0, 7) ?? period,
    },
  });

  return (
    <form
      className="management-form"
      noValidate
      onSubmit={form.handleSubmit(onSubmit)}
    >
      <div className="management-form-grid">
        <label className="form-field">
          <span>Expense category</span>
          <select {...form.register("category")}>
            {EXPENSE_CATEGORIES.map((category) => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Monthly budget (USD)</span>
          <input
            aria-label="Budget amount in dollars"
            aria-invalid={Boolean(form.formState.errors.amount)}
            inputMode="decimal"
            placeholder="0.00"
            type="text"
            {...form.register("amount")}
          />
          {form.formState.errors.amount && (
            <span className="field-error" role="alert">
              {form.formState.errors.amount.message}
            </span>
          )}
        </label>
        <label className="form-field">
          <span>Budget month</span>
          <input
            aria-invalid={Boolean(form.formState.errors.period)}
            type="month"
            {...form.register("period")}
          />
          {form.formState.errors.period && (
            <span className="field-error" role="alert">
              {form.formState.errors.period.message}
            </span>
          )}
        </label>
      </div>

      {submitError ? (
        <p className="form-error-summary" role="alert">
          {submitError}
        </p>
      ) : null}
      <div className="form-actions">
        <Button onClick={onCancel} type="button" variant="ghost">
          Cancel
        </Button>
        <Button disabled={isSubmitting} type="submit" variant="primary">
          {isSubmitting ? "Saving…" : initial ? "Save changes" : "Add budget"}
        </Button>
      </div>
    </form>
  );
}
