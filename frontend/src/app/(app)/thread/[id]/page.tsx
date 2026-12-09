"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { fetchApi } from "@/lib/api";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { LoadingSpinner } from "@/components/ui/LoadingState";

interface ThreadTimelineEvent {
  id: string;
  type: string;
  timestamp: string;
  from: string | null;
  snippet: string | null;
}

interface ThreadData {
  id: string;
  subject: string | null;
  first_message_at: string | null;
  classification: {
    intent: string;
    urgency: string;
    importance: string;
    actionability: string;
  };
  participants: any[];
  timeline: ThreadTimelineEvent[];
}

export default function ThreadIntelligencePage() {
  const params = useParams();
  const threadId = params.id as string;
  
  const [data, setData] = useState<ThreadData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!threadId) return;

    const loadThread = async () => {
      try {
        setLoading(true);
        const res = await fetchApi<ThreadData>(`/api/threads/${threadId}`);
        if ((res as any).error) {
          setError((res as any).error);
        } else {
          setData(res);
        }
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    loadThread();
  }, [threadId]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <LoadingSpinner className="h-8 w-8" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="p-8 text-destructive">
        Error loading thread: {error || "No data available"}
      </div>
    );
  }

  return (
    <div className="p-8 max-w-4xl mx-auto space-y-6">
      <div className="flex justify-between items-start">
        <div>
          <Badge variant="muted" className="mb-2">{data.classification.intent.toUpperCase()}</Badge>
          <h1 className="text-3xl font-semibold tracking-tight text-foreground">{data.subject || "(No Subject)"}</h1>
          <p className="text-muted-foreground mt-2">Started: {data.first_message_at ? new Date(data.first_message_at).toLocaleString() : "Unknown"}</p>
        </div>
        <Button variant="outline">Open in Provider</Button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="md:col-span-2 space-y-6">
          <Card className="border-primary">
            <CardHeader>
              <CardTitle className="text-primary text-sm uppercase tracking-wider font-semibold">AI Summary</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-foreground">
                (Classification summary will appear here once AI processes the thread)
              </p>
              <div className="mt-4 p-3 bg-muted rounded-md border border-surface-border">
                <p className="text-sm font-semibold uppercase tracking-wider text-muted-foreground mb-1">Recommended Action</p>
                <p className="text-sm font-medium text-primary">{data.classification.actionability}</p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Timeline</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4 relative before:absolute before:inset-0 before:ml-2 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-0.5 before:bg-gradient-to-b before:from-transparent before:via-surface-border before:to-transparent">
                {data.timeline.map((event, idx) => (
                  <div key={event.id} className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group is-active">
                    <div className="flex items-center justify-center w-5 h-5 rounded-full border-2 border-surface-border bg-surface shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 shadow"></div>
                    <div className="w-[calc(100%-2rem)] md:w-[calc(50%-1.5rem)] p-4 rounded border border-surface-border bg-muted shadow-sm">
                      <div className="flex items-center justify-between space-x-2 mb-1">
                        <div className="font-bold text-foreground text-sm">{event.from || "Unknown"}</div>
                        <time className="font-mono text-xs text-muted-foreground">{new Date(event.timestamp).toLocaleString()}</time>
                      </div>
                      <p className="text-sm text-muted-foreground truncate">{event.snippet}</p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Thread State</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Actionability</p>
                <p className="font-medium mt-1 text-risk-medium">{data.classification.actionability}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Importance</p>
                <Badge variant={data.classification.importance === "High" ? "high" : "muted"} className="mt-1">
                  {data.classification.importance}
                </Badge>
              </div>
              <div>
                <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Urgency</p>
                <p className="font-medium mt-1">{data.classification.urgency}</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
