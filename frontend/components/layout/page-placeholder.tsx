import Link from "next/link";
import { ArrowLeft, type LucideIcon } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

interface PagePlaceholderProps {
  title: string;
  description: string;
  milestoneNote: string;
  plannedCapabilities: string[];
  icon: LucideIcon;
}

export function PagePlaceholder({
  title,
  description,
  milestoneNote,
  plannedCapabilities,
  icon: Icon,
}: PagePlaceholderProps) {
  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Card>
        <CardHeader className="flex flex-col gap-3 border-b border-[#EAEAEA] sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-[#EAEAEA] bg-[#F8F8F8] text-[#AA0003]">
              <Icon className="h-4 w-4" />
            </div>
            <div>
              <CardTitle className="text-base">{title}</CardTitle>
              <CardDescription className="mt-0.5">{description}</CardDescription>
            </div>
          </div>
          <Badge variant="default">{milestoneNote}</Badge>
        </CardHeader>
        <CardContent className="space-y-4 pt-4">
          <div className="rounded-md border border-[#EAEAEA] bg-[#F8F8F8] p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-[#737373]">
              Module Scope
            </p>
            <ul className="mt-2.5 space-y-2 text-[13px] text-[#242424]">
              {plannedCapabilities.map((item) => (
                <li key={item} className="flex items-start gap-2.5">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#AA0003]" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="flex items-center justify-between">
            <p className="text-xs text-[#737373]">
              Scheduled for upcoming milestone implementation.
            </p>
            <Link href="/">
              <Button variant="outline" size="sm">
                <ArrowLeft className="h-3.5 w-3.5" />
                Back to Overview
              </Button>
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
