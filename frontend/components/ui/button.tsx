import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-md text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#AA0003]/25 disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        default: "bg-[#AA0003] text-white hover:bg-[#8E0002]",
        secondary:
          "border border-[#EAEAEA] bg-[#F8F8F8] text-[#242424] hover:bg-[#EFEFEF]",
        outline:
          "border border-[#EAEAEA] bg-white text-[#242424] hover:bg-[#F8F8F8]",
        ghost: "text-[#737373] hover:bg-[#F8F8F8] hover:text-[#242424]",
        highlight:
          "bg-[#FFEDD5] text-[#AA0003] hover:bg-[#FFE3BE]",
      },
      size: {
        default: "h-8.5 px-3.5 text-[13px]",
        sm: "h-7.5 px-2.5 text-xs",
        lg: "h-9.5 px-4 text-sm",
        icon: "h-8 w-8",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  )
);
Button.displayName = "Button";
