"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useAuth } from "@/lib/auth-context";
import { ApiError } from "@/lib/api";
import { Button, Input } from "@/components/ui/primitives";

const registerSchema = z.object({
  displayName: z.string().min(2, "Enter at least 2 characters.").max(120),
  email: z.string().email("Enter a valid email address."),
  password: z.string().min(8, "Use at least 8 characters.").max(128),
});

type RegisterForm = z.infer<typeof registerSchema>;

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (values: RegisterForm) => {
    setServerError(null);
    try {
      await registerUser(values.email, values.password, values.displayName);
      router.push("/");
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Unable to create account.");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-omega-bg p-4">
      <div className="w-full max-w-md rounded-2xl border border-omega-border bg-omega-surface p-7 shadow-2xl">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-omega-indigo/40 bg-omega-indigo/15 text-lg font-bold text-omega-cyan">
            Ω
          </div>
          <div>
            <h1 className="text-lg font-semibold text-omega-text">Create Researcher Account</h1>
            <p className="text-xs text-omega-subtle">Private workspace by default</p>
          </div>
        </div>

        {serverError && (
          <div
            role="alert"
            className="mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200"
          >
            {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <div>
            <label htmlFor="displayName" className="block text-xs font-medium text-omega-muted mb-1">
              Display name
            </label>
            <Input
              id="displayName"
              placeholder="Dr. Ada Lovelace"
              {...register("displayName")}
            />
            {errors.displayName && (
              <p className="mt-1 text-xs text-rose-300">{errors.displayName.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="email" className="block text-xs font-medium text-omega-muted mb-1">
              Email
            </label>
            <Input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="ada@example.org"
              {...register("email")}
            />
            {errors.email && (
              <p className="mt-1 text-xs text-rose-300">{errors.email.message}</p>
            )}
          </div>

          <div>
            <label htmlFor="password" className="block text-xs font-medium text-omega-muted mb-1">
              Password (8+ characters)
            </label>
            <Input
              id="password"
              type="password"
              autoComplete="new-password"
              placeholder="••••••••"
              {...register("password")}
            />
            {errors.password && (
              <p className="mt-1 text-xs text-rose-300">{errors.password.message}</p>
            )}
          </div>

          <Button type="submit" className="w-full" disabled={isSubmitting}>
            {isSubmitting ? "Creating account…" : "Create account"}
          </Button>
        </form>

        <p className="mt-5 text-center text-xs text-omega-muted">
          Already have an account?{" "}
          <Link href="/login" className="text-omega-cyan hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
