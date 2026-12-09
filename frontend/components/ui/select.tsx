import * as React from "react";
import { cn } from "@/lib/utils";

export const Select = React.forwardRef<
  HTMLSelectElement,
  React.SelectHTMLAttributes<HTMLSelectElement>
>(({ className, children, ...props }, ref) => (
  <select
    ref={ref}
    className={cn(
      "flex h-8.5 w-full rounded-md border border-[#EAEAEA] bg-white px-3 py-1.5 text-[13px] text-[#242424] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#AA0003]/20 focus-visible:border-[#AA0003] disabled:cursor-not-allowed disabled:bg-[#F8F8F8] disabled:opacity-70",
      className
    )}
    {...props}
  >
    {children}
  </select>
));
Select.displayName = "Select";
