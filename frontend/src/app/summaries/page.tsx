"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

export default function SummariesPage() {
  const [search, setSearch] = useState("");
  const { data: summaries, isLoading } = useQuery({
    queryKey: ["summaries", search],
    queryFn: () => api.listSummaries(search || undefined),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-2xl font-semibold">Summaries</h1>
        <div className="flex gap-2">
          <Input
            placeholder="Search by title..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="sm:w-64"
          />
          <a href={api.downloadZipUrl()}>
            <Button variant="outline">Download all (.zip)</Button>
          </a>
        </div>
      </div>

      {isLoading && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-20 w-full" />
          ))}
        </div>
      )}

      {!isLoading && summaries?.length === 0 && (
        <p className="text-muted-foreground">No summaries yet — submit a video from the Dashboard.</p>
      )}

      <div className="space-y-3">
        {summaries?.map((summary) => (
          <Link key={summary.id} href={`/summaries/${summary.id}`}>
            <Card className="transition-colors hover:bg-muted/50">
              <CardHeader className="flex-row items-center justify-between space-y-0">
                <CardTitle className="text-base font-medium">{summary.source.title}</CardTitle>
                <Badge variant="secondary">{summary.source.type}</Badge>
              </CardHeader>
              <CardContent className="flex items-center justify-between text-sm text-muted-foreground">
                <span>{summary.source.channel ?? "—"}</span>
                <span>{summary.created_at ? new Date(summary.created_at).toLocaleString() : ""}</span>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
