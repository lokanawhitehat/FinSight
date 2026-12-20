"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useForm, useWatch } from "react-hook-form";
import { z } from "zod";
import Button from "@/components/ui/Button";
import {
  EXPENSE_CATEGORIES,
  INCOME_CATEGORIES,
  TRANSACTION_CATEGORIES,
} from "@/types/api";
import type {
  TransactionResponse,
  TransactionType,
  TransactionWrite,
} from "@/types/api";

const MAX_AMOUNT_CENTS = 2_147_483_647;

function amountToCents(value: string): number {
  const [whole, fraction = ""] = value.split(".");
  return Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
}

function isValidDate(value: string): boolean {
  const parsed = new Date(`${value}T00:00:00Z`);
  return (
    !Number.isNaN(parsed.getTime()) &&
    parsed.toISOString().slice(0, 10) === value
  );
}

const transactionFormSchema = z
  .object({
    transaction_date: z
      .string()
      .regex(/^\d{4}-\d{2}-\d{2}$/, "Choose a transaction date.")
      .refine(isValidDate, "Enter a valid calendar date."),
    transaction_type: z.enum(["income", "expense"]),
    category: z.enum(TRANSACTION_CATEGORIES),
    subcategory: z.string().trim().min(1).max(64),
    description: z.string().trim().min(1, "Enter a description.").max(255),
    amount: z
      .string()
      .regex(/^\d+(?:\.\d{1,2})?$/, "Enter an amount with up to two decimal places.")
      .refine((value) => {
        const cents = amountToCents(value);
        return Number.isSafeInteger(cents) && cents >= 1 && cents <= MAX_AMOUNT_CENTS;
      }, "Enter a positive amount within the supported range."),
    payment_method: z.string().trim().min(1).max(64),
    currency: z.string().regex(/^[A-Z]{3}$/, "Use a three-letter uppercase currency code."),
    transaction_status: z.enum(["completed", "pending", "reversed"]),
  })
  .superRefine((values, context) => {
    const categoryValid =
      values.transaction_type === "income"
        ? INCOME_CATEGORIES.some((category) => category === values.category)
        : EXPENSE_CATEGORIES.some((category) => category === values.category);
    if (!categoryValid) {
      context.addIssue({
        code: "custom",
        message: "Choose a category matching the transaction type.",
        path: ["category"],
      });
    }
  })
  .transform(({ amount, ...values }) => ({
    ...values,
    amount_cents: amountToCents(amount),
  }));

type TransactionFormInput = z.input<typeof transactionFormSchema>;

function todayLocal(): string {
  const today = new Date();
  return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
}

export default function TransactionForm({
  initial,
  isSubmitting = false,
  submitError,
  onCancel,
  onSubmit,
}: {
  initial?: TransactionResponse;
  isSubmitting?: boolean;
  submitError?: string | null;
  onCancel: () => void;
  onSubmit: (values: TransactionWrite) => Promise<void>;
}) {
  const form = useForm<TransactionFormInput, undefined, TransactionWrite>({
    resolver: zodResolver(transactionFormSchema),
    defaultValues: {
      transaction_date: initial?.transaction_date ?? todayLocal(),
      transaction_type: initial?.transaction_type ?? "expense",
      category: initial?.category ?? "Groceries",
      subcategory: initial?.subcategory ?? "Unspecified",
      description: initial?.description ?? "",
      amount: initial ? (initial.amount_cents / 100).toFixed(2) : "",
      payment_method: initial?.payment_method ?? "Unspecified",
      currency: initial?.currency ?? "USD",
      transaction_status: initial?.transaction_status ?? "completed",
    },
  });
  const transactionType = useWatch({
    control: form.control,
    name: "transaction_type",
  });
  const availableCategories =
    transactionType === "income" ? INCOME_CATEGORIES : EXPENSE_CATEGORIES;

  function changeType(type: TransactionType) {
    form.setValue("transaction_type", type, { shouldValidate: true });
    form.setValue("category", type === "income" ? "Salary" : "Housing", {
      shouldValidate: true,
    });
  }

  return (
    <form
      className="management-form"
      noValidate
      onSubmit={form.handleSubmit(onSubmit)}
    >
      <div className="management-form-grid">
        <label className="form-field">
          <span>Date</span>
          <input
            aria-invalid={Boolean(form.formState.errors.transaction_date)}
            type="date"
            {...form.register("transaction_date")}
          />
          {form.formState.errors.transaction_date && (
            <span className="field-error" role="alert">
              {form.formState.errors.transaction_date.message}
            </span>
          )}
        </label>
        <label className="form-field">
          <span>Type</span>
          <select
            {...form.register("transaction_type", {
              onChange: (event) => changeType(event.target.value as TransactionType),
            })}
          >
            <option value="expense">Expense</option>
            <option value="income">Income</option>
          </select>
        </label>
        <label className="form-field">
          <span>Category</span>
          <select {...form.register("category")}>
            {availableCategories.map((category) => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>
          {form.formState.errors.category && (
            <span className="field-error" role="alert">
              {form.formState.errors.category.message}
            </span>
          )}
        </label>
        <label className="form-field">
          <span>Amount (USD)</span>
          <input
            aria-label="Amount in dollars"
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
        <label className="form-field form-field-wide">
          <span>Description</span>
          <input
            aria-invalid={Boolean(form.formState.errors.description)}
            maxLength={255}
            {...form.register("description")}
          />
          {form.formState.errors.description && (
            <span className="field-error" role="alert">
              {form.formState.errors.description.message}
            </span>
          )}
        </label>
        <label className="form-field">
          <span>Subcategory</span>
          <input maxLength={64} {...form.register("subcategory")} />
        </label>
        <label className="form-field">
          <span>Payment method</span>
          <input maxLength={64} {...form.register("payment_method")} />
        </label>
        <label className="form-field">
          <span>Currency</span>
          <input maxLength={3} {...form.register("currency")} />
        </label>
        <label className="form-field">
          <span>Status</span>
          <select {...form.register("transaction_status")}>
            <option value="completed">Completed</option>
            <option value="pending">Pending</option>
            <option value="reversed">Reversed</option>
          </select>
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
          {isSubmitting ? "Saving…" : initial ? "Save changes" : "Add transaction"}
        </Button>
      </div>
    </form>
  );
}
