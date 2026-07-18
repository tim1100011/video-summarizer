"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Skeleton } from "@/components/ui/skeleton";
import { api, ApiError } from "@/lib/api";
import type { AppSettings } from "@/lib/types";

export default function SettingsPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Settings</h1>
      <Tabs defaultValue="connection">
        <TabsList>
          <TabsTrigger value="connection">LLM &amp; Chunking</TabsTrigger>
          <TabsTrigger value="prompts">Prompts</TabsTrigger>
          <TabsTrigger value="export">Obsidian &amp; Export</TabsTrigger>
        </TabsList>
        <TabsContent value="connection">
          <ConnectionSettings />
        </TabsContent>
        <TabsContent value="prompts">
          <PromptsSettings />
        </TabsContent>
        <TabsContent value="export">
          <ExportSettings />
        </TabsContent>
      </Tabs>
    </div>
  );
}

function useSettingsForm() {
  const queryClient = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ["settings"], queryFn: api.getSettings });
  const [form, setForm] = useState<AppSettings | null>(null);

  // Seed the editable form from the fetched settings exactly once. This is a
  // deliberate render-time state adjustment (not an effect) per React's
  // "adjusting state when a prop changes" pattern.
  if (data && !form) {
    setForm(data);
  }

  const mutation = useMutation({
    mutationFn: (settings: AppSettings) => api.updateSettings(settings),
    onSuccess: (settings) => {
      queryClient.setQueryData(["settings"], settings);
      toast.success("Settings saved");
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Could not save settings"),
  });

  return { form, setForm, isLoading, mutation };
}

function ConnectionSettings() {
  const { form, setForm, isLoading, mutation } = useSettingsForm();

  if (isLoading || !form) return <Skeleton className="h-96 w-full" />;

  return (
    <Card>
      <CardHeader>
        <CardTitle>LLM connection</CardTitle>
        <CardDescription>
          Any OpenAI-compatible server works: LM Studio, Ollama, vLLM, llama.cpp server, etc.
        </CardDescription>
      </CardHeader>
      <CardContent className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="llm_base_url">Base URL</Label>
          <Input
            id="llm_base_url"
            value={form.llm_base_url}
            onChange={(e) => setForm({ ...form, llm_base_url: e.target.value })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="llm_model_name">Model name</Label>
          <Input
            id="llm_model_name"
            value={form.llm_model_name}
            onChange={(e) => setForm({ ...form, llm_model_name: e.target.value })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="llm_api_key">API key (optional)</Label>
          <Input
            id="llm_api_key"
            type="password"
            value={form.llm_api_key ?? ""}
            onChange={(e) => setForm({ ...form, llm_api_key: e.target.value || null })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="llm_temperature">Temperature</Label>
          <Input
            id="llm_temperature"
            type="number"
            step="0.1"
            min={0}
            max={2}
            value={form.llm_temperature}
            onChange={(e) => setForm({ ...form, llm_temperature: Number(e.target.value) })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="llm_max_tokens">Max tokens</Label>
          <Input
            id="llm_max_tokens"
            type="number"
            min={1}
            value={form.llm_max_tokens}
            onChange={(e) => setForm({ ...form, llm_max_tokens: Number(e.target.value) })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="preferred_languages">Preferred caption languages</Label>
          <Input
            id="preferred_languages"
            value={form.preferred_languages.join(", ")}
            onChange={(e) =>
              setForm({
                ...form,
                preferred_languages: e.target.value.split(",").map((s) => s.trim()).filter(Boolean),
              })
            }
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="chunk_size">Chunk size (chars)</Label>
          <Input
            id="chunk_size"
            type="number"
            min={1000}
            value={form.chunk_size}
            onChange={(e) => setForm({ ...form, chunk_size: Number(e.target.value) })}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="chunk_overlap">Chunk overlap (chars)</Label>
          <Input
            id="chunk_overlap"
            type="number"
            min={0}
            value={form.chunk_overlap}
            onChange={(e) => setForm({ ...form, chunk_overlap: Number(e.target.value) })}
          />
        </div>
        <div className="flex items-center justify-between rounded-md border p-3 sm:col-span-2">
          <div>
            <Label htmlFor="disable_thinking">Disable model &quot;thinking&quot;</Label>
            <p className="text-sm text-muted-foreground">
              Appends /no_think to prompts for reasoning models (e.g. Qwen 3.x) to skip the reasoning phase.
            </p>
          </div>
          <Switch
            id="disable_thinking"
            checked={form.disable_thinking}
            onCheckedChange={(checked) => setForm({ ...form, disable_thinking: checked })}
          />
        </div>
      </CardContent>
      <CardFooter>
        <Button onClick={() => mutation.mutate(form)} disabled={mutation.isPending}>
          {mutation.isPending ? "Saving..." : "Save"}
        </Button>
      </CardFooter>
    </Card>
  );
}

function ExportSettings() {
  const { form, setForm, isLoading, mutation } = useSettingsForm();

  if (isLoading || !form) return <Skeleton className="h-64 w-full" />;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Obsidian export</CardTitle>
        <CardDescription>
          Notes are written into the bind-mounted vault folder (see <code>docker-compose.yml</code>), under this
          subfolder.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-2">
          <Label htmlFor="obsidian_vault_subpath">Vault subfolder</Label>
          <Input
            id="obsidian_vault_subpath"
            value={form.obsidian_vault_subpath}
            onChange={(e) => setForm({ ...form, obsidian_vault_subpath: e.target.value })}
          />
        </div>
        <div className="flex items-center justify-between rounded-md border p-3">
          <div>
            <Label htmlFor="obsidian_auto_export">Auto-export on completion</Label>
            <p className="text-sm text-muted-foreground">
              Automatically export every summary to the vault as soon as it finishes.
            </p>
          </div>
          <Switch
            id="obsidian_auto_export"
            checked={form.obsidian_auto_export}
            onCheckedChange={(checked) => setForm({ ...form, obsidian_auto_export: checked })}
          />
        </div>
        <div className="flex items-center justify-between rounded-md border p-3">
          <div>
            <p className="font-medium">Download everything</p>
            <p className="text-sm text-muted-foreground">All summaries and transcripts as a single zip file.</p>
          </div>
          <a href={api.downloadZipUrl()}>
            <Button variant="outline">Download all (.zip)</Button>
          </a>
        </div>
      </CardContent>
      <CardFooter>
        <Button onClick={() => mutation.mutate(form)} disabled={mutation.isPending}>
          {mutation.isPending ? "Saving..." : "Save"}
        </Button>
      </CardFooter>
    </Card>
  );
}

function PromptsSettings() {
  const queryClient = useQueryClient();
  const { data: prompts, isLoading } = useQuery({ queryKey: ["prompts"], queryFn: api.listPrompts });
  const [drafts, setDrafts] = useState<Record<string, string>>({});

  const updateMutation = useMutation({
    mutationFn: ({ key, label, content }: { key: string; label: string; content: string }) =>
      api.updatePrompt(key, label, content),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["prompts"] });
      toast.success("Prompt saved");
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Could not save prompt"),
  });

  const resetMutation = useMutation({
    mutationFn: (key: string) => api.resetPrompt(key),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["prompts"] });
      toast.success("Prompt reset to default");
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Could not reset prompt"),
  });

  if (isLoading) return <Skeleton className="h-96 w-full" />;

  return (
    <div className="space-y-4">
      {prompts?.map((prompt) => {
        const value = drafts[prompt.key] ?? prompt.content;
        return (
          <Card key={prompt.key}>
            <CardHeader>
              <CardTitle className="text-base">{prompt.label}</CardTitle>
              <CardDescription>{prompt.key}</CardDescription>
            </CardHeader>
            <CardContent>
              <Textarea
                rows={8}
                value={value}
                onChange={(e) => setDrafts((prev) => ({ ...prev, [prompt.key]: e.target.value }))}
              />
            </CardContent>
            <CardFooter className="gap-2">
              <Button
                onClick={() => updateMutation.mutate({ key: prompt.key, label: prompt.label, content: value })}
                disabled={updateMutation.isPending}
              >
                Save
              </Button>
              <Button variant="outline" onClick={() => resetMutation.mutate(prompt.key)} disabled={resetMutation.isPending}>
                Reset to default
              </Button>
            </CardFooter>
          </Card>
        );
      })}
    </div>
  );
}
