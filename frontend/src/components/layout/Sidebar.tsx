"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function Sidebar() {
  const pathname = usePathname();

  const links = [
    { name: "Overview", href: "/overview" },
    { name: "Review Queue", href: "/review" },
    { name: "Mailbox Audit", href: "/audit" },
    { name: "AI Proposals", href: "/proposals" },
    { name: "Activity Log", href: "/activity" },
    { name: "Automation", href: "/automation" },
    { name: "Settings", href: "/settings" },
  ];

  return (
    <aside className="w-64 border-r border-surface-border bg-surface flex flex-col h-full">
      <div className="p-6">
        <h1 className="text-lg font-semibold text-foreground tracking-tight">AI Inbox Ops</h1>
        <p className="text-xs text-muted-foreground mt-1">Professional Control Center</p>
      </div>
      <nav className="flex-1 px-4 space-y-1">
        {links.map((link) => {
          const isActive = pathname.startsWith(link.href);
          return (
            <Link
              key={link.name}
              href={link.href}
              className={`flex items-center px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                isActive
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:bg-muted hover:text-foreground"
              }`}
            >
              {link.name}
            </Link>
          );
        })}
      </nav>
      <div className="p-4 border-t border-surface-border">
        <div className="text-xs text-muted-foreground">
          <p>Read-Only Mode</p>
          <p>No mailbox mutations allowed</p>
        </div>
      </div>
    </aside>
  );
}
