import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const alertVariants = cva("w-full rounded-lg border p-3 text-sm", {
  variants: {
    variant: {
      default:
        "border-[var(--color-border)] bg-[var(--color-surface-subtle)] text-[var(--color-text-secondary)]",
      success:
        "border-[var(--color-success-border)] bg-[var(--color-success-bg)] text-[var(--color-success-text)]",
      error:
        "border-[var(--color-error-border)] bg-[var(--color-error-bg)] text-[var(--color-error-text)]"
    }
  },
  defaultVariants: {
    variant: "default"
  }
});

type AlertProps = React.HTMLAttributes<HTMLDivElement> &
  VariantProps<typeof alertVariants>;

function Alert({ className, variant, ...props }: AlertProps) {
  return <div className={cn(alertVariants({ variant }), className)} {...props} />;
}

export { Alert };
