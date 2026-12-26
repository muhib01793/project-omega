import React from "react";
import { cn } from "@/lib/utils";

export function Card({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-xl border border-omega-border bg-omega-surface/95 shadow-sm",
        className
      )}
      {...props}
    />
  );
}

export function CardHeader({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("p-4 pb-2 flex items-start justify-between gap-3", className)} {...props} />;
}

export function CardTitle({
  className,
  ...props
}: React.HTMLAttributes<HTMLHeadingElement>) {
  return <h3 className={cn("text-sm font-semibold tracking-tight text-omega-text", className)} {...props} />;
}

export function CardContent({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("p-4 pt-2", className)} {...props} />;
}

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: "sm" | "md";
}

export function Button({
  className,
  variant = "primary",
  size = "md",
  ...props
}: ButtonProps) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-lg font-medium transition disabled:opacity-50 disabled:cursor-not-allowed",
        size === "sm" ? "px-3 py-1.5 text-xs" : "px-4 py-2 text-sm",
        variant === "primary" &&
          "bg-omega-indigo text-white hover:bg-indigo-500 shadow-sm shadow-indigo-950/50",
        variant === "secondary" &&
          "border border-omega-borderStrong bg-omega-elevated text-omega-text hover:bg-slate-800",
        variant === "ghost" && "text-omega-muted hover:text-omega-text hover:bg-omega-elevated",
        variant === "danger" &&
          "border border-rose-500/40 bg-rose-500/15 text-rose-200 hover:bg-rose-500/25",
        className
      )}
      {...props}
    />
  );
}

export function Input({ className, ...props }: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "w-full rounded-lg border border-omega-borderStrong bg-omega-bg px-3 py-2 text-sm text-omega-text placeholder:text-omega-subtle focus:border-omega-cyan focus:outline-none",
        className
      )}
      {...props}
    />
  );
}

export function Textarea({
  className,
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        "w-full rounded-lg border border-omega-borderStrong bg-omega-bg px-3 py-2 text-sm text-omega-text placeholder:text-omega-subtle focus:border-omega-cyan focus:outline-none",
        className
      )}
      {...props}
    />
  );
}

export function Select({ className, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn(
        "w-full rounded-lg border border-omega-borderStrong bg-omega-bg px-3 py-2 text-sm text-omega-text focus:border-omega-cyan focus:outline-none",
        className
      )}
      {...props}
    />
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-omega-borderStrong bg-omega-bg/50 px-6 py-10 text-center">
      {icon && <div className="mb-3 text-omega-subtle">{icon}</div>}
      <h4 className="text-sm font-medium text-omega-text">{title}</h4>
      <p className="mt-1 max-w-md text-xs text-omega-muted">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
