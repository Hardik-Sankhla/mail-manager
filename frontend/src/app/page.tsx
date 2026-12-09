"use client";

import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";

export default function OnboardingPage() {
  const handleConnect = () => {
    // Redirects to the backend auth endpoint
    window.location.href = "http://127.0.0.1:8000/auth/gmail/start";
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <div className="max-w-md w-full">
        <Card className="shadow-lg">
          <CardHeader>
            <CardTitle className="text-2xl">Connect your mailbox</CardTitle>
            <CardDescription>
              AI Inbox Operations needs read access to your Gmail to build the semantic intelligence layer.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-4">
              <div className="flex items-start gap-3">
                <div className="mt-0.5">
                  <Badge variant="outline">READ-ONLY</Badge>
                </div>
                <div className="text-sm text-muted-foreground">
                  <p className="font-medium text-foreground">What the AI can read</p>
                  <p>Your emails, senders, and thread histories will be analyzed to detect workflows and relationships.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="mt-0.5">
                  <Badge variant="low">SAFE</Badge>
                </div>
                <div className="text-sm text-muted-foreground">
                  <p className="font-medium text-foreground">What it cannot modify</p>
                  <p>The first analysis is strictly read-only. The system will not send, archive, or delete any emails.</p>
                </div>
              </div>
            </div>

            <Button onClick={handleConnect} size="lg" className="w-full">
              Connect Gmail
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
