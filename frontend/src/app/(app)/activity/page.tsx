"use client";

import { useEffect, useState } from "react";
import { fetchApi } from "@/lib/api";
import { useMailbox } from "@/lib/MailboxContext";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { LoadingSpinner } from "@/components/ui/LoadingState";

interface ActivityItem {
  id: string;
  time: string;
  desc: string;
  type: string;
  allowUndo: boolean;
}

interface ActivityData {
  activities: ActivityItem[];
}

export default function ActivityLogPage() {
  const { activeMailboxId } = useMailbox();
  const [data, setData] = useState<ActivityData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeMailboxId) {
      setLoading(false);
      return;
    }

    const loadActivity = async () => {
      try {
        setLoading(true);
        const res = await fetchApi<ActivityData>(`/api/mailboxes/${activeMailboxId}/operations/activity`);
        setData(res);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    loadActivity();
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
        Error loading activity: {error || "No data available"}
      </div>
    );
  }

  return (
    <div className="p-8 max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight text-foreground">Activity & Audit Log</h1>
        <p className="text-muted-foreground mt-2">
          A transparent record of all AI actions, human approvals, and system events.
        </p>
      </div>

      <Card>
        <CardContent className="p-0">
          <div className="divide-y divide-surface-border">
            {data.activities.length === 0 ? (
              <div className="p-8 text-center text-muted-foreground">
                No activity logged yet.
              </div>
            ) : (
              data.activities.map((event) => (
                <div key={event.id} className="p-4 flex items-center justify-between hover:bg-muted/50 transition-colors">
                  <div className="flex items-start gap-4">
                    <div className="w-20 text-xs font-mono text-muted-foreground pt-0.5">
                      {event.time}
                    </div>
                    <div>
                      <p className="text-sm font-medium text-foreground">{event.desc}</p>
                      <p className="text-xs text-muted-foreground mt-0.5 capitalize">{event.type} event</p>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    {event.allowUndo && (
                      <Button variant="ghost" size="sm" className="text-muted-foreground" disabled>
                        Undo
                      </Button>
                    )}
                    <Button variant="outline" size="sm">Inspect</Button>
                  </div>
                </div>
              ))
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
