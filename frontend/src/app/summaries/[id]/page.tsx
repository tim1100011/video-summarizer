"use client";

import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { api, ApiError } from "@/lib/api";

export default function SummaryDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();

  const { data: summary, isLoading } = useQuery({
    queryKey: ["summary", id],
    queryFn: () => api.getSummary(id),
  });

  const exportMutation = useMutation({
    mutationFn: () => api.exportToObsidian(id),
    onSuccess: () => toast.success("Exported to Obsidian vault"),
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Export failed"),
  });

  const deleteMutation = useMutation({
    mutationFn: () => api.deleteSummary(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["summaries"] });
      toast.success("Summary deleted");
      router.push("/summaries");
    },
    onError: (err) => toast.error(err instanceof ApiError ? err.message : "Delete failed"),
  });

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-2/3" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (!summary) {
    return <p className="text-muted-foreground">Summary not found.</p>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold">{summary.source.title}</h1>
          <div className="mt-2 flex items-center gap-2 text-sm text-muted-foreground">
            <Badge variant="secondary">{summary.source.type}</Badge>
            {summary.source.channel && <span>{summary.source.channel}</span>}
            {summary.source.url && (
              <a href={summary.source.url} target="_blank" rel="noreferrer" className="underline underline-offset-2">
                source
              </a>
            )}
          </div>
        </div>
        <div className="flex gap-2">
          <a href={api.downloadZipUrl([summary.id])}>
            <Button variant="outline">Download</Button>
          </a>
          <Button variant="outline" onClick={() => exportMutation.mutate()} disabled={exportMutation.isPending}>
            {exportMutation.isPending ? "Exporting..." : "Export to Obsidian"}
          </Button>
          <Dialog>
            <DialogTrigger render={<Button variant="destructive">Delete</Button>} />
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Delete this summary?</DialogTitle>
                <DialogDescription>
                  This removes it from the app. Files already exported to Obsidian are not affected.
                </DialogDescription>
              </DialogHeader>
              <DialogFooter>
                <Button variant="destructive" onClick={() => deleteMutation.mutate()} disabled={deleteMutation.isPending}>
                  {deleteMutation.isPending ? "Deleting..." : "Delete"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      <Tabs defaultValue="summary">
        <TabsList>
          <TabsTrigger value="summary">Summary</TabsTrigger>
          <TabsTrigger value="transcript">Transcript</TabsTrigger>
        </TabsList>
        <TabsContent value="summary" className="prose prose-sm dark:prose-invert max-w-none">
          <ReactMarkdown>{summary.summary_markdown}</ReactMarkdown>
        </TabsContent>
        <TabsContent value="transcript">
          <p className="whitespace-pre-wrap text-sm text-muted-foreground">{summary.transcript_text}</p>
        </TabsContent>
      </Tabs>
    </div>
  );
}
