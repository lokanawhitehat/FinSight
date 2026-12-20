"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  createBudget,
  createTransaction,
  deleteBudget,
  deleteTransaction,
  updateBudget,
  updateTransaction,
  type BudgetWrite,
} from "@/services/management";
import { invalidateFinancialResources } from "@/services/query-cache";
import type { TransactionWrite } from "@/types/api";

export function useFinanceMutations() {
  const queryClient = useQueryClient();
  const invalidate = () => invalidateFinancialResources(queryClient);

  return {
    createTransaction: useMutation({
      mutationFn: createTransaction,
      onSuccess: invalidate,
    }),
    updateTransaction: useMutation({
      mutationFn: ({
        transactionId,
        values,
      }: {
        transactionId: string;
        values: Partial<TransactionWrite>;
      }) => updateTransaction(transactionId, values),
      onSuccess: invalidate,
    }),
    deleteTransaction: useMutation({
      mutationFn: deleteTransaction,
      onSuccess: invalidate,
    }),
    createBudget: useMutation({
      mutationFn: createBudget,
      onSuccess: invalidate,
    }),
    updateBudget: useMutation({
      mutationFn: ({
        budgetId,
        values,
      }: {
        budgetId: number;
        values: Partial<BudgetWrite>;
      }) => updateBudget(budgetId, values),
      onSuccess: invalidate,
    }),
    deleteBudget: useMutation({
      mutationFn: deleteBudget,
      onSuccess: invalidate,
    }),
  };
}
