"use client";

import { useEffect, useState } from "react";
import { fetchApi } from "@/lib/api";
import { useMailbox } from "@/lib/MailboxContext";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { LoadingSpinner } from "@/components/ui/LoadingState";

interface ReviewItem {
  id: string;
  subject: string;
  fromName: string;
  fromEmail: string;
  category: string;
  intent: string;
  importance: "High" | "Medium" | "Low";
  actionability: string;
  reasoning: string;
}

interface ReviewData {
  items: ReviewItem[];
}

export default function ReviewQueuePage() {
  const { activeMailboxId } = useMailbox();
  const [data, setData] = useState<ReviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeMailboxId) {
      setLoading(false);
      return;
    }

    const loadReview = async () => {
      try {
        setLoading(true);
        const res = await fetchApi<ReviewData>(`/api/mailboxes/${activeMailboxId}/intelligence/review`);
        setData(res);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    loadReview();
  }, [activeMailboxId]);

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
        Error loading review queue: {error || "No data available"}
      </div>
    );
  }

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight text-foreground">Review Queue</h1>
        <p className="text-muted-foreground mt-2">
          The system surfaces uncertain decisions here. Your corrections improve future accuracy.
        </p>
      </div>

      <div className="space-y-6">
        {data.items.length === 0 ? (
          <p className="text-muted-foreground">The review queue is currently empty.</p>
        ) : (
          data.items.map((item) => (
            <Card key={item.id} className="border-l-4 border-l-risk-medium">
              <CardHeader>
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle className="text-lg">{item.subject}</CardTitle>
                    <CardDescription className="mt-1">
                      From: <span className="font-medium text-foreground">{item.fromName} ({item.fromEmail})</span>
                    </CardDescription>
                  </div>
                  <Button variant="outline" size="sm">View Email</Button>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                
                <div className="bg-muted p-4 rounded-md space-y-4 border border-surface-border">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Category</p>
                      <p className="font-medium mt-1">{item.category}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Intent</p>
                      <p className="font-medium mt-1">{item.intent}</p>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Importance</p>
                      <Badge variant={item.importance === "High" ? "high" : "muted"} className="mt-1">{item.importance}</Badge>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Actionability</p>
                      <p className="font-medium mt-1 text-primary">{item.actionability}</p>
                    </div>
                  </div>

                  <div className="pt-4 border-t border-surface-border">
                    <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold mb-1">Why (AI Reasoning)</p>
                    <p className="text-sm italic text-foreground">
                      "{item.reasoning}"
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <Button>Accept & Keep Unchanged</Button>
                  <Button variant="outline">Correct Classification</Button>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
