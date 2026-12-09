"use client";

import { useEffect, useState } from "react";
import { fetchApi } from "@/lib/api";
import { useMailbox } from "@/lib/MailboxContext";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { LoadingSpinner } from "@/components/ui/LoadingState";

interface Cluster {
  id: string;
  name: string;
  count: number;
  percentage: number;
  description: string;
}

interface AuditData {
  clusters: Cluster[];
  topSenders: any[];
}

export default function AuditPage() {
  const { activeMailboxId } = useMailbox();
  const [data, setData] = useState<AuditData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeMailboxId) {
      setLoading(false);
      return;
    }

    const loadAudit = async () => {
      try {
        setLoading(true);
        const res = await fetchApi<AuditData>(`/api/mailboxes/${activeMailboxId}/intelligence/audit`);
        setData(res);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    loadAudit();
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
        Error loading audit data: {error || "No data available"}
      </div>
    );
  }

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight text-foreground">Mailbox Audit</h1>
        <p className="text-muted-foreground mt-2">
          Understand what the AI discovered in your mailbox before applying any automation.
        </p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="py-4">
            <CardDescription>Total Threads</CardDescription>
            <CardTitle className="text-2xl">0</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="py-4">
            <CardDescription>Active Senders</CardDescription>
            <CardTitle className="text-2xl">0</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="py-4">
            <CardDescription>Organizations</CardDescription>
            <CardTitle className="text-2xl">0</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader className="py-4">
            <CardDescription>Detected Workflows</CardDescription>
            <CardTitle className="text-2xl">0</CardTitle>
          </CardHeader>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>AI Proposed Organization</CardTitle>
          <CardDescription>
            The system has clustered your historical data into semantic categories. These are proposals, not permanent truths.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {data.clusters.length === 0 ? (
              <p className="text-sm text-muted-foreground py-4">No clusters detected yet. The AI is still analyzing your mailbox.</p>
            ) : (
              data.clusters.map((category) => (
                <div key={category.id} className="flex items-center justify-between p-4 border border-surface-border rounded-md hover:bg-muted/50 transition-colors">
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-semibold text-foreground">{category.name}</p>
                      <Badge variant="muted">{category.count} items</Badge>
                    </div>
                    <p className="text-sm text-muted-foreground mt-1">{category.description}</p>
                  </div>
                  <Button variant="outline" size="sm">Review Details</Button>
                </div>
              ))
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
