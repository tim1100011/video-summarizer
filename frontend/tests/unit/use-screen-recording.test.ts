import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useScreenRecording } from "@/hooks/use-screen-recording";

class FakeTrack {
  kind: string;
  stopped = false;
  private listeners: Record<string, (() => void)[]> = {};
  constructor(kind: string) {
    this.kind = kind;
  }
  stop() {
    this.stopped = true;
  }
  addEventListener(event: string, cb: () => void) {
    (this.listeners[event] ??= []).push(cb);
  }
  removeEventListener() {}
  emit(event: string) {
    this.listeners[event]?.forEach((cb) => cb());
  }
}

class FakeMediaStream {
  private tracks: FakeTrack[];
  constructor(tracks: FakeTrack[] = []) {
    this.tracks = tracks;
  }
  getTracks() {
    return this.tracks;
  }
  getVideoTracks() {
    return this.tracks.filter((t) => t.kind === "video");
  }
  getAudioTracks() {
    return this.tracks.filter((t) => t.kind === "audio");
  }
}

class FakeMediaRecorder {
  static isTypeSupported = vi.fn().mockReturnValue(true);
  state: "inactive" | "recording" = "recording";
  mimeType = "video/webm";
  ondataavailable: ((e: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  constructor(public stream: unknown, public options?: unknown) {}
  start = vi.fn();
  stop = vi.fn(() => {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["chunk"]) });
    this.onstop?.();
  });
}

class FakeAudioContext {
  createMediaStreamSource = vi.fn(() => ({ connect: vi.fn() }));
  createMediaStreamDestination = vi.fn(() => ({
    stream: new FakeMediaStream([new FakeTrack("audio")]),
  }));
  close = vi.fn().mockResolvedValue(undefined);
}

function screenStreamWithAudio() {
  return new FakeMediaStream([new FakeTrack("video"), new FakeTrack("audio")]);
}

function micStream() {
  return new FakeMediaStream([new FakeTrack("audio")]);
}

describe("useScreenRecording", () => {
  beforeEach(() => {
    vi.stubGlobal("MediaStream", FakeMediaStream);
    vi.stubGlobal("MediaRecorder", FakeMediaRecorder);
    vi.stubGlobal("AudioContext", FakeAudioContext);
    Object.defineProperty(global.navigator, "mediaDevices", {
      value: {
        getDisplayMedia: vi.fn().mockResolvedValue(screenStreamWithAudio()),
        getUserMedia: vi.fn().mockResolvedValue(micStream()),
      },
      configurable: true,
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("starts recording and produces a blob on stop", async () => {
    const { result } = renderHook(() => useScreenRecording());

    await act(async () => {
      await result.current.start();
    });
    expect(result.current.state).toBe("recording");
    expect(result.current.previewStream).not.toBeNull();

    let blob: Blob | null = null;
    await act(async () => {
      blob = await result.current.stop();
    });

    expect(blob).toBeInstanceOf(Blob);
    expect(result.current.state).toBe("idle");
    expect(result.current.previewStream).toBeNull();
  });

  it("continues with screen audio only if the microphone is denied", async () => {
    (navigator.mediaDevices.getUserMedia as ReturnType<typeof vi.fn>).mockRejectedValue(
      new Error("Permission denied")
    );
    const { result } = renderHook(() => useScreenRecording());

    await act(async () => {
      await result.current.start();
    });

    expect(result.current.state).toBe("recording");
    expect(result.current.error).toBeNull();
  });

  it("sets an error state when the browser doesn't support screen capture", async () => {
    Object.defineProperty(global.navigator, "mediaDevices", {
      value: {},
      configurable: true,
    });
    const { result } = renderHook(() => useScreenRecording());

    await act(async () => {
      await result.current.start();
    });

    expect(result.current.state).toBe("error");
    expect(result.current.error).toMatch(/isn't supported/i);
  });

  it("stops and cleans up when the user ends screen sharing via the browser control", async () => {
    const screen = screenStreamWithAudio();
    (navigator.mediaDevices.getDisplayMedia as ReturnType<typeof vi.fn>).mockResolvedValue(screen);
    const { result } = renderHook(() => useScreenRecording());

    await act(async () => {
      await result.current.start();
    });
    expect(result.current.state).toBe("recording");

    const videoTrack = screen.getVideoTracks()[0] as unknown as FakeTrack;
    await act(async () => {
      videoTrack.emit("ended");
    });

    await waitFor(() => expect(result.current.state).toBe("idle"));
  });
});
