"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

export default function SettingsPage() {
  return (
    <div className="p-8 max-w-4xl mx-auto space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight text-foreground">Settings</h1>
        <p className="text-muted-foreground mt-2">Manage your connected accounts and AI preferences.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Connected Accounts</CardTitle>
          <CardDescription>Mailboxes actively managed by AI Inbox Operations.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between p-4 border border-surface-border rounded-md">
            <div className="flex items-center gap-4">
              <div className="h-10 w-10 bg-muted rounded-full flex items-center justify-center">
                <span className="font-bold text-muted-foreground">G</span>
              </div>
              <div>
                <p className="font-medium">example@gmail.com</p>
                <div className="flex items-center gap-2 mt-1">
                  <Badge variant="low">Active</Badge>
                  <Badge variant="outline">Read-Only</Badge>
                </div>
              </div>
            </div>
            <Button variant="outline" className="text-risk-high border-risk-high hover:bg-risk-high-bg">Disconnect</Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Automation Permissions</CardTitle>
          <CardDescription>Control what the AI is allowed to do automatically.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium">Read & Analyze Mailbox</p>
                <p className="text-sm text-muted-foreground">Allow AI to ingest and classify emails.</p>
              </div>
              <Badge variant="default">Enabled</Badge>
            </div>
            
            <div className="flex items-center justify-between opacity-50">
              <div>
                <p className="font-medium">Modify Labels / Folders</p>
                <p className="text-sm text-muted-foreground">Allow AI to move emails based on your policies.</p>
              </div>
              <Badge variant="outline">Disabled (Phase 3)</Badge>
            </div>

            <div className="flex items-center justify-between opacity-50">
              <div>
                <p className="font-medium">Archive / Delete</p>
                <p className="text-sm text-muted-foreground">Allow AI to archive or trash promotional emails.</p>
              </div>
              <Badge variant="outline">Disabled (Phase 3)</Badge>
            </div>
          </div>
        </CardContent>
      </Card>
      
      <Card className="border-risk-high">
        <CardHeader>
          <CardTitle className="text-risk-high">Danger Zone</CardTitle>
          <CardDescription>Irreversible actions related to your data.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-foreground">Wipe local database</p>
              <p className="text-sm text-muted-foreground">Deletes all locally synced emails and semantic analysis. Does NOT delete from Gmail.</p>
            </div>
            <Button variant="danger">Wipe Data</Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
