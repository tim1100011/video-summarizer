"use client";

import { useEffect, useRef } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { useJob } from "@/hooks/use-job";
import { useQueryClient } from "@tanstack/react-query";

const STATUS_VARIANT: Record<string, "default" | "secondary" | "destructive"> = {
  queued: "secondary",
  running: "default",
  succeeded: "default",
  failed: "destructive",
};

export function JobStatusCard({ jobId, title }: { jobId: string; title: string }) {
  const { data: job } = useJob(jobId);
  const queryClient = useQueryClient();
  const notified = useRef(false);

  useEffect(() => {
    if (!job || notified.current) return;
    if (job.status === "succeeded") {
      notified.current = true;
      toast.success(`"${title}" summarized successfully`);
      queryClient.invalidateQueries({ queryKey: ["summaries"] });
    } else if (job.status === "failed") {
      notified.current = true;
      toast.error(`"${title}" failed: ${job.error_message ?? "unknown error"}`);
    }
  }, [job, title, queryClient]);

  if (!job) return null;

  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-base font-medium">{title}</CardTitle>
        <Badge variant={STATUS_VARIANT[job.status]}>{job.status}</Badge>
      </CardHeader>
      <CardContent className="space-y-2">
        <Progress value={job.progress} />
        <p className="text-sm text-muted-foreground">
          {job.status === "failed" ? job.error_message : job.message ?? "Working..."}
        </p>
        {job.status === "succeeded" && job.type && (
          <Link href="/summaries" className="text-sm underline underline-offset-2">
            View in Summaries
          </Link>
        )}
      </CardContent>
    </Card>
  );
}
