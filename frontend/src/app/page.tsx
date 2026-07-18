"use client";

import { useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { JobStatusCard } from "@/components/job-status-card";
import { api, ApiError } from "@/lib/api";
import type { Job } from "@/lib/types";

interface TrackedJob {
  id: string;
  title: string;
}

export default function DashboardPage() {
  const [jobs, setJobs] = useState<TrackedJob[]>([]);

  function trackJob(job: Job, title: string) {
    setJobs((prev) => [{ id: job.id, title }, ...prev]);
  }

  return (
    <div className="space-y-8">
      <Card>
        <CardHeader>
          <CardTitle>Summarize a video</CardTitle>
          <CardDescription>
            The transcript is fetched (or transcribed locally), summarized by your configured local LLM, and saved.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Tabs defaultValue="youtube">
            <TabsList>
              <TabsTrigger value="youtube">YouTube URL</TabsTrigger>
              <TabsTrigger value="upload">Upload file</TabsTrigger>
            </TabsList>
            <TabsContent value="youtube">
              <YoutubeForm onJobStarted={trackJob} />
            </TabsContent>
            <TabsContent value="upload">
              <UploadForm onJobStarted={trackJob} />
            </TabsContent>
          </Tabs>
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

function YoutubeForm({ onJobStarted }: { onJobStarted: (job: Job, title: string) => void }) {
  const [url, setUrl] = useState("");

  const submitYoutube = useMutation({
    mutationFn: (videoUrl: string) => api.submitYoutube(videoUrl),
    onSuccess: (job, videoUrl) => {
      onJobStarted(job, videoUrl);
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
    <form onSubmit={handleSubmit} className="flex flex-col gap-3 pt-4 sm:flex-row">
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
  );
}

const ACCEPTED_FILE_TYPES = "video/*,audio/*";

function UploadForm({ onJobStarted }: { onJobStarted: (job: Job, title: string) => void }) {
  const [file, setFile] = useState<File | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const submitUpload = useMutation({
    mutationFn: (selected: File) => api.submitFile("upload", selected, selected.name),
    onSuccess: (job, selected) => {
      onJobStarted(job, selected.name);
      setFile(null);
      if (inputRef.current) inputRef.current.value = "";
      toast.info("Upload received — transcribing and summarizing");
    },
    onError: (err) => {
      toast.error(err instanceof ApiError ? err.message : "Could not upload file");
    },
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    submitUpload.mutate(file);
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-3 pt-4 sm:flex-row">
      <div className="flex-1 space-y-2">
        <Label htmlFor="upload-file" className="sr-only">
          Video or audio file
        </Label>
        <Input
          id="upload-file"
          ref={inputRef}
          type="file"
          accept={ACCEPTED_FILE_TYPES}
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
        <p className="text-xs text-muted-foreground">
          Audio is extracted and transcribed locally with faster-whisper, then summarized like any other video.
        </p>
      </div>
      <Button type="submit" disabled={submitUpload.isPending || !file}>
        {submitUpload.isPending ? "Uploading..." : "Summarize"}
      </Button>
    </form>
  );
}
