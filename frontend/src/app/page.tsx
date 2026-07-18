"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { JobStatusCard } from "@/components/job-status-card";
import { api, ApiError } from "@/lib/api";

interface TrackedJob {
  id: string;
  title: string;
}

export default function DashboardPage() {
  const [url, setUrl] = useState("");
  const [jobs, setJobs] = useState<TrackedJob[]>([]);

  const submitYoutube = useMutation({
    mutationFn: (videoUrl: string) => api.submitYoutube(videoUrl),
    onSuccess: (job, videoUrl) => {
      setJobs((prev) => [{ id: job.id, title: videoUrl }, ...prev]);
      setUrl("");
      toast.info("Summarization started");
    },
    onError: (err) => {
      toast.error(err instanceof ApiError ? err.message : "Could not submit video");
    },
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!url.trim()) return;
    submitYoutube.mutate(url.trim());
  }

  return (
    <div className="space-y-8">
      <Card>
        <CardHeader>
          <CardTitle>Summarize a YouTube video</CardTitle>
          <CardDescription>
            Paste a link. The transcript is fetched, summarized by your configured local LLM, and saved.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row">
            <div className="flex-1 space-y-2">
              <Label htmlFor="youtube-url" className="sr-only">
                YouTube URL
              </Label>
              <Input
                id="youtube-url"
                placeholder="https://www.youtube.com/watch?v=..."
                value={url}
                onChange={(e) => setUrl(e.target.value)}
              />
            </div>
            <Button type="submit" disabled={submitYoutube.isPending || !url.trim()}>
              {submitYoutube.isPending ? "Submitting..." : "Summarize"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {jobs.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-medium text-muted-foreground">Recent submissions</h2>
          <div className="space-y-3">
            {jobs.map((job) => (
              <JobStatusCard key={job.id} jobId={job.id} title={job.title} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
