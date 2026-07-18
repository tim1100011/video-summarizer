"use client";

import { useCallback, useRef, useState } from "react";

export type RecordingState = "idle" | "starting" | "recording" | "stopping" | "error";

interface UseScreenRecordingResult {
  state: RecordingState;
  error: string | null;
  elapsedSeconds: number;
  previewStream: MediaStream | null;
  start: () => Promise<void>;
  stop: () => Promise<Blob | null>;
}

const PREFERRED_MIME_TYPES = ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"];

function pickMimeType(): string | undefined {
  if (typeof MediaRecorder === "undefined" || !MediaRecorder.isTypeSupported) return undefined;
  return PREFERRED_MIME_TYPES.find((type) => MediaRecorder.isTypeSupported(type));
}

/**
 * Captures the screen (+ system audio where the browser/OS support it) mixed
 * with the microphone via the Web Audio API, so both sides of a meeting end
 * up in one recorded track. Stopping (recorder.stop, the tab's native "Stop
 * sharing" control, or a track ending) always tears down every stream.
 */
export function useScreenRecording(): UseScreenRecordingResult {
  const [state, setState] = useState<RecordingState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [previewStream, setPreviewStream] = useState<MediaStream | null>(null);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const tracksRef = useRef<MediaStreamTrack[]>([]);
  const audioContextRef = useRef<AudioContext | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const stopResolveRef = useRef<((blob: Blob | null) => void) | null>(null);

  const cleanup = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    tracksRef.current.forEach((track) => track.stop());
    tracksRef.current = [];
    audioContextRef.current?.close().catch(() => {});
    audioContextRef.current = null;
    setPreviewStream(null);
  }, []);

  const stop = useCallback((): Promise<Blob | null> => {
    return new Promise((resolve) => {
      const recorder = recorderRef.current;
      if (!recorder || recorder.state === "inactive") {
        cleanup();
        setState("idle");
        resolve(null);
        return;
      }
      stopResolveRef.current = resolve;
      setState("stopping");
      recorder.stop();
    });
  }, [cleanup]);

  const start = useCallback(async () => {
    setError(null);
    setState("starting");
    try {
      if (!navigator.mediaDevices?.getDisplayMedia) {
        throw new Error("Screen recording isn't supported in this browser.");
      }

      const screenStream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: true });

      let micStream: MediaStream | null = null;
      try {
        micStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      } catch {
        // Microphone is optional — fall back to screen/system audio only.
      }

      const audioContext = new AudioContext();
      audioContextRef.current = audioContext;
      const destination = audioContext.createMediaStreamDestination();

      const screenAudioTracks = screenStream.getAudioTracks();
      if (screenAudioTracks.length > 0) {
        audioContext.createMediaStreamSource(new MediaStream(screenAudioTracks)).connect(destination);
      }
      if (micStream) {
        audioContext.createMediaStreamSource(micStream).connect(destination);
      }

      const combined = new MediaStream([...screenStream.getVideoTracks(), ...destination.stream.getAudioTracks()]);

      tracksRef.current = [...screenStream.getTracks(), ...(micStream ? micStream.getTracks() : [])];

      // The browser's own "Stop sharing" control ends the video track directly.
      screenStream.getVideoTracks()[0]?.addEventListener("ended", () => {
        void stop();
      });

      setPreviewStream(screenStream);

      const recorder = new MediaRecorder(combined, { mimeType: pickMimeType() });
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "video/webm" });
        cleanup();
        setState("idle");
        stopResolveRef.current?.(blob);
        stopResolveRef.current = null;
      };
      recorderRef.current = recorder;
      recorder.start();

      setElapsedSeconds(0);
      timerRef.current = setInterval(() => setElapsedSeconds((s) => s + 1), 1000);
      setState("recording");
    } catch (err) {
      cleanup();
      setState("error");
      setError(err instanceof Error ? err.message : "Could not start screen recording.");
    }
  }, [cleanup, stop]);

  return { state, error, elapsedSeconds, previewStream, start, stop };
}
