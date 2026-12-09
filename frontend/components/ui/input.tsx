import * as React from "react";
import { cn } from "@/lib/utils";

export const Input = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement>
>(({ className, type = "text", ...props }, ref) => (
  <input
    ref={ref}
    type={type}
    className={cn(
      "flex h-8.5 w-full rounded-md border border-[#EAEAEA] bg-white px-3 py-1.5 text-[13px] text-[#242424] placeholder:text-[#737373] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#AA0003]/20 focus-visible:border-[#AA0003] disabled:cursor-not-allowed disabled:bg-[#F8F8F8] disabled:opacity-70",
      className
    )}
    {...props}
  />
));
Input.displayName = "Input";
