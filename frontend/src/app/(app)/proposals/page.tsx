"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

export default function ProposalsPage() {
  return (
    <div className="p-8 max-w-5xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight text-foreground">AI Organization Proposal</h1>
        <p className="text-muted-foreground mt-2">
          Review semantic clusters detected in your mailbox.
        </p>
      </div>

      <Card className="border-risk-medium">
        <CardHeader>
          <div className="flex justify-between items-start">
            <div>
              <CardTitle className="text-2xl flex items-center gap-2">
                PROMOTIONAL
                <Badge variant="muted">18,922 conversations</Badge>
              </CardTitle>
              <CardDescription className="mt-2">
                <span className="font-semibold text-foreground">Why:</span> Mostly marketing/promotional messages with no detected active relationship.
              </CardDescription>
            </div>
            <Badge variant="low">High Confidence</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-6">
          
          <div>
            <h4 className="text-sm font-semibold mb-3 uppercase tracking-wider text-muted-foreground">Representative Examples</h4>
            <div className="space-y-2">
              <div className="text-sm p-3 bg-muted rounded-md border border-surface-border">
                <span className="font-medium">marketing@wayfair.com</span> - Huge Savings on Outdoor Furniture!
              </div>
              <div className="text-sm p-3 bg-muted rounded-md border border-surface-border">
                <span className="font-medium">newsletter@medium.com</span> - Top stories for you today
              </div>
              <div className="text-sm p-3 bg-muted rounded-md border border-surface-border">
                <span className="font-medium">info@doordash.com</span> - $0 delivery fee this weekend
              </div>
            </div>
          </div>

          <div>
            <h4 className="text-sm font-semibold mb-3 uppercase tracking-wider text-muted-foreground">Potential False Positives</h4>
            <div className="text-sm p-3 bg-risk-medium-bg text-risk-medium rounded-md border border-risk-medium">
              <span className="font-medium">founders@startup.com</span> - "Early access to our new product" (May be a personal connection)
            </div>
          </div>

          <div className="flex items-center gap-3 pt-4 border-t border-surface-border">
            <Button>Approve Cluster</Button>
            <Button variant="outline">Modify Rules</Button>
            <Button variant="ghost" className="text-risk-high hover:text-risk-high">Reject</Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
