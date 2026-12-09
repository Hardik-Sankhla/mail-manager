"use client";

import { useEffect, useState } from "react";
import { fetchApi } from "@/lib/api";
import { useMailbox } from "@/lib/MailboxContext";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { LoadingSpinner } from "@/components/ui/LoadingState";

interface DashboardData {
  metrics: {
    needsYou: number;
    waiting: number;
    upcoming: number;
    reviewQueue: number;
  };
  needsYou: any[];
  waiting: any[];
  upcoming: any[];
  reviewQueue: any[];
}

export default function OverviewPage() {
  const { activeMailboxId } = useMailbox();
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeMailboxId) {
      setLoading(false);
      return;
    }

    const loadDashboard = async () => {
      try {
        setLoading(true);
        const res = await fetchApi<DashboardData>(`/api/mailboxes/${activeMailboxId}/dashboard/overview`);
        setData(res);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    loadDashboard();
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
        Error loading dashboard: {error || "No data available"}
      </div>
    );
  }

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight text-foreground">Good morning.</h1>
        <p className="text-muted-foreground mt-2 text-lg">
          You have <strong className="text-foreground">{data.metrics.needsYou}</strong> things that need you,{" "}
          <strong className="text-foreground">{data.metrics.waiting}</strong> conversations waiting on others, and{" "}
          <strong className="text-foreground">{data.metrics.reviewQueue}</strong> items that need review.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
        {/* Needs You */}
        <Card className="border-l-4 border-l-risk-high flex flex-col">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-risk-high"></span>
              Needs You
            </CardTitle>
            <CardDescription>Action required on your part.</CardDescription>
          </CardHeader>
          <CardContent className="flex-1 flex flex-col justify-between">
            {data.needsYou.length === 0 ? (
              <p className="text-sm text-muted-foreground py-4">You're all caught up!</p>
            ) : (
              <div className="space-y-4">
                {data.needsYou.slice(0, 3).map((item, idx) => (
                  <div key={idx} className="flex flex-col space-y-1">
                    <span className="text-sm font-medium">{item.title}</span>
                    <span className="text-xs text-muted-foreground">{item.subtitle}</span>
                  </div>
                ))}
              </div>
            )}
            <Button variant="ghost" size="sm" className="w-full text-primary mt-4 self-end">
              View all {data.metrics.needsYou} items →
            </Button>
          </CardContent>
        </Card>

        {/* Waiting */}
        <Card className="border-l-4 border-l-risk-medium flex flex-col">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-risk-medium"></span>
              Waiting
            </CardTitle>
            <CardDescription>Awaiting external response.</CardDescription>
          </CardHeader>
          <CardContent className="flex-1 flex flex-col justify-between">
            {data.waiting.length === 0 ? (
              <p className="text-sm text-muted-foreground py-4">No pending items.</p>
            ) : (
              <div className="space-y-4">
                {data.waiting.slice(0, 3).map((item, idx) => (
                  <div key={idx} className="flex flex-col space-y-1">
                    <span className="text-sm font-medium">{item.title}</span>
                    <span className="text-xs text-muted-foreground">{item.subtitle}</span>
                  </div>
                ))}
              </div>
            )}
            <Button variant="ghost" size="sm" className="w-full text-primary mt-4 self-end">
              View all {data.metrics.waiting} items →
            </Button>
          </CardContent>
        </Card>

        {/* Upcoming */}
        <Card className="border-l-4 border-l-primary flex flex-col">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-primary"></span>
              Upcoming
            </CardTitle>
            <CardDescription>Time-sensitive events.</CardDescription>
          </CardHeader>
          <CardContent className="flex-1 flex flex-col justify-between">
            {data.upcoming.length === 0 ? (
              <p className="text-sm text-muted-foreground py-4">Nothing scheduled soon.</p>
            ) : (
              <div className="space-y-4">
                {data.upcoming.slice(0, 3).map((item, idx) => (
                  <div key={idx} className="flex flex-col space-y-1">
                    <span className="text-sm font-medium">{item.title}</span>
                    <span className="text-xs text-muted-foreground">{item.subtitle}</span>
                  </div>
                ))}
              </div>
            )}
            <Button variant="ghost" size="sm" className="w-full text-primary mt-4 self-end">
              View all {data.metrics.upcoming} items →
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Review Queue Summary */}
      <Card>
        <CardHeader>
          <CardTitle>Review</CardTitle>
          <CardDescription>Low-confidence classifications and potential automation changes.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-between p-4 bg-muted rounded-md">
            <div>
              <p className="font-medium text-foreground">{data.metrics.reviewQueue} Items pending human review</p>
              <p className="text-sm text-muted-foreground mt-1">Reviewing helps the AI learn your preferences.</p>
            </div>
            <Button>Start Review</Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
