import React from "react";

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: "default" | "muted" | "low" | "medium" | "high" | "critical" | "outline";
}

export function Badge({ className = "", variant = "default", children, ...props }: BadgeProps) {
  const baseStyles = "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors";
  
  const variants = {
    default: "border-transparent bg-primary text-primary-foreground",
    muted: "border-transparent bg-muted text-muted-foreground",
    outline: "text-foreground border-surface-border",
    low: "border-transparent bg-risk-low-bg text-risk-low",
    medium: "border-transparent bg-risk-medium-bg text-risk-medium",
    high: "border-transparent bg-risk-high-bg text-risk-high",
    critical: "border-transparent bg-risk-critical-bg text-risk-critical",
  };

  return (
    <span className={`${baseStyles} ${variants[variant]} ${className}`} {...props}>
      {children}
    </span>
  );
}
