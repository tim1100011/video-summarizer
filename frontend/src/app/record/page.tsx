"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { JobStatusCard } from "@/components/job-status-card";
import { RecordingPreview } from "@/components/recording-preview";
import { useScreenRecording } from "@/hooks/use-screen-recording";
import { api, ApiError } from "@/lib/api";
import type { Job } from "@/lib/types";

interface TrackedJob {
  id: string;
  title: string;
}

function formatElapsed(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60)
    .toString()
    .padStart(2, "0");
  const seconds = (totalSeconds % 60).toString().padStart(2, "0");
  return `${minutes}:${seconds}`;
}

export default function RecordPage() {
  const [title, setTitle] = useState("");
  const [jobs, setJobs] = useState<TrackedJob[]>([]);
  const { state, error, elapsedSeconds, previewStream, start, stop } = useScreenRecording();

  const submitRecording = useMutation({
    mutationFn: ({ blob, name }: { blob: Blob; name: string }) => api.submitFile("recording", blob, name),
    onSuccess: (job: Job, { name }) => {
      setJobs((prev) => [{ id: job.id, title: name }, ...prev]);
      toast.info("Recording uploaded — transcribing and summarizing");
    },
    onError: (err) => {
      toast.error(err instanceof ApiError ? err.message : "Could not upload the recording");
    },
  });

  async function handleStop() {
    const blob = await stop();
    if (!blob || blob.size === 0) {
      toast.error("No audio/video was captured.");
      return;
    }
    const label = title.trim() || `Recording ${new Date().toISOString().replace(/[:.]/g, "-")}`;
    // The backend also sanitizes this, but keep it filesystem-safe here too
    // (no "/" or other path-meaningful characters) since it's used as a
    // display name and shows up as-is in job status cards.
    const safeLabel = label.replace(/[\\/:*?"<>|]/g, "-");
    submitRecording.mutate({ blob, name: `${safeLabel}.webm` });
    setTitle("");
  }

  const isRecording = state === "recording" || state === "stopping";

  return (
    <div className="space-y-8">
      <Card>
        <CardHeader>
          <CardTitle>Record a screen share</CardTitle>
          <CardDescription>
            Captures your screen plus system audio (where your browser/OS supports sharing it) mixed with your
            microphone — good for recording online meetings. Only the audio is transcribed; the recording itself
            isn&apos;t kept after upload.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {!isRecording && (
            <div className="space-y-2">
              <Label htmlFor="recording-title">Title (optional)</Label>
              <Input
                id="recording-title"
                placeholder="Weekly sync — 2026-07-18"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>
          )}

          <RecordingPreview stream={previewStream} />

          {error && <p className="text-sm text-destructive">{error}</p>}

          <div className="flex items-center gap-3">
            {!isRecording ? (
              <Button onClick={start} disabled={state === "starting"}>
                {state === "starting" ? "Requesting access..." : "Start recording"}
              </Button>
            ) : (
              <>
                <Button variant="destructive" onClick={handleStop} disabled={state === "stopping"}>
                  {state === "stopping" ? "Stopping..." : "Stop & Summarize"}
                </Button>
                <span className="font-mono text-sm text-muted-foreground">{formatElapsed(elapsedSeconds)}</span>
              </>
            )}
          </div>
        </CardContent>
      </Card>

      {jobs.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-medium text-muted-foreground">Recent recordings</h2>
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
