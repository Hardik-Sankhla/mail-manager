"use client";

import { useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { fetchApi } from "@/lib/api";
import { useMailbox } from "@/lib/MailboxContext";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { LoadingSpinner } from "@/components/ui/LoadingState";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

interface SyncStatus {
  status: string;
  progress_current: number | null;
  started_at: string | null;
  updated_at: string | null;
}

export default function AnalysisPage() {
  const [status, setStatus] = useState<SyncStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();
  const searchParams = useSearchParams();
  const { activeMailboxId, setActiveMailboxId } = useMailbox();
  
  const urlMailboxId = searchParams.get("mailbox_id");
  const mailboxIdToUse = urlMailboxId || activeMailboxId;

  useEffect(() => {
    if (urlMailboxId && urlMailboxId !== activeMailboxId) {
      setActiveMailboxId(urlMailboxId);
    }
  }, [urlMailboxId, activeMailboxId, setActiveMailboxId]);

  useEffect(() => {
    if (!mailboxIdToUse) return;

    let interval: NodeJS.Timeout;

    const pollStatus = async () => {
      try {
        const data = await fetchApi<SyncStatus>(`/api/mailboxes/${mailboxIdToUse}/sync/status`);
        setStatus(data);
        setLoading(false);

        // If not started or none, trigger sync
        if (data.status === "none") {
          await fetchApi(`/api/mailboxes/${mailboxIdToUse}/sync`, { method: "POST" });
        }

        // If completed, move to overview
        if (data.status === "completed") {
          router.push("/overview");
        }
      } catch (err: any) {
        setError(err.message);
        setLoading(false);
      }
    };

    pollStatus();
    interval = setInterval(pollStatus, 3000);

    return () => clearInterval(interval);
  }, [mailboxIdToUse, router]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <div className="max-w-md w-full">
        <Card className="shadow-sm">
          <CardHeader>
            <CardTitle className="text-2xl">Understanding your inbox</CardTitle>
            <CardDescription>
              We are analyzing your mailbox history to detect relationships and potential workflows.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {error ? (
              <div className="p-4 border border-risk-high bg-risk-high-bg text-risk-high rounded-md">
                <p className="font-semibold">Analysis Failed</p>
                <p className="text-sm">{error}</p>
                <Button variant="outline" className="mt-4 w-full" onClick={() => window.location.reload()}>
                  Retry
                </Button>
              </div>
            ) : (
              <>
                <div className="flex flex-col items-center justify-center py-6">
                  <LoadingSpinner className="h-10 w-10 text-primary mb-4" />
                  <p className="font-medium">Syncing Historical Data...</p>
                  <p className="text-sm text-muted-foreground">Status: {status?.status || "Starting"}</p>
                </div>

                <div className="space-y-3 pt-4 border-t border-surface-border">
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-muted-foreground">Current Phase</span>
                    <Badge variant="muted">{status?.status || "Starting"}</Badge>
                  </div>
                  <div className="flex justify-between items-center text-sm">
                    <span className="text-muted-foreground">Progress</span>
                    <span className="font-mono text-xs">{status?.progress_current || 0} messages synced</span>
                  </div>
                </div>

                <Button variant="outline" className="w-full mt-4" onClick={() => router.push("/overview")}>
                  Skip to Overview (Dev)
                </Button>
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
