"use client";

import { useEffect, useState } from "react";
import { fetchApi } from "@/lib/api";
import { useMailbox } from "@/lib/MailboxContext";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { LoadingSpinner } from "@/components/ui/LoadingState";

interface PolicyItem {
  id: string;
  name: string;
  description: string;
  status: "Enabled" | "Disabled";
  when: string;
  then: string;
  riskLevel: "Low" | "Medium" | "High";
  requiredConfidence: string;
  lastTriggered: string;
}

interface PolicyData {
  policies: PolicyItem[];
}

export default function AutomationPage() {
  const { activeMailboxId } = useMailbox();
  const [data, setData] = useState<PolicyData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!activeMailboxId) {
      setLoading(false);
      return;
    }

    const loadPolicies = async () => {
      try {
        setLoading(true);
        const res = await fetchApi<PolicyData>(`/api/mailboxes/${activeMailboxId}/operations/policies`);
        setData(res);
      } catch (err: any) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    loadPolicies();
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
        Error loading policies: {error || "No data available"}
      </div>
    );
  }

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-8">
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight text-foreground">Automation Policies</h1>
          <p className="text-muted-foreground mt-2">
            Manage semantic rules that dictate how the AI handles incoming mail.
          </p>
        </div>
        <Button>Create Policy</Button>
      </div>

      <div className="space-y-4">
        {data.policies.length === 0 ? (
          <p className="text-muted-foreground">No automation policies have been created yet.</p>
        ) : (
          data.policies.map((policy) => (
            <Card key={policy.id} className={policy.riskLevel === "High" ? "border-l-4 border-l-risk-high" : ""}>
              <CardHeader>
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle className="text-lg">{policy.name}</CardTitle>
                    <CardDescription className="mt-1">{policy.description}</CardDescription>
                  </div>
                  <Badge variant={policy.status === "Enabled" ? "default" : "muted"}>{policy.status}</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="bg-muted p-4 rounded-md text-sm border border-surface-border font-medium">
                  <span className="text-muted-foreground">WHEN</span> {policy.when}<br/>
                  <span className="text-muted-foreground mt-2 block">THEN</span> {policy.then}
                </div>
                
                <div className="grid grid-cols-3 gap-4 text-sm">
                  <div>
                    <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Risk Level</p>
                    <Badge variant={policy.riskLevel.toLowerCase() as any} className="mt-1">{policy.riskLevel}</Badge>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Required Confidence</p>
                    <p className="font-medium mt-1">{policy.requiredConfidence}</p>
                  </div>
                  <div>
                    <p className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">Last Triggered</p>
                    <p className="font-medium mt-1">{policy.lastTriggered}</p>
                  </div>
                </div>
                
                <div className="pt-4 flex justify-end gap-2 border-t border-surface-border">
                  <Button variant="outline" size="sm">Edit</Button>
                  <Button variant="ghost" size="sm" className="text-risk-high hover:text-risk-high">
                    {policy.status === "Enabled" ? "Disable" : "Enable"}
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
