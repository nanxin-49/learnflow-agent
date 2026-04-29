import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center rounded-md px-2 py-1 text-xs font-medium",
  {
    variants: {
      variant: {
        default: "bg-[var(--color-primary)] text-white",
        secondary: "bg-[var(--color-bg-muted)] text-[var(--color-text-secondary)]",
        outline: "border border-[var(--color-border-strong)] bg-white text-[var(--color-text-secondary)]",
        success: "bg-[var(--color-success-bg)] text-[var(--color-success-text)]",
        warning: "bg-[var(--color-warning-bg)] text-[var(--color-warning-text)]",
        destructive: "bg-[var(--color-error-bg)] text-[var(--color-error-text)]"
      }
    },
    defaultVariants: {
      variant: "default"
    }
  }
);

type BadgeProps = React.HTMLAttributes<HTMLDivElement> &
  VariantProps<typeof badgeVariants>;

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
