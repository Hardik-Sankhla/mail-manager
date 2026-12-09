"use client";

import React, { createContext, useContext, useState, useEffect } from "react";

interface MailboxContextType {
  activeMailboxId: string | null;
  setActiveMailboxId: (id: string | null) => void;
}

const MailboxContext = createContext<MailboxContextType | undefined>(undefined);

export function MailboxProvider({ children }: { children: React.ReactNode }) {
  const [activeMailboxId, setActiveMailboxId] = useState<string | null>(null);

  useEffect(() => {
    // Load from local storage on mount
    const saved = localStorage.getItem("activeMailboxId");
    if (saved) {
      setActiveMailboxId(saved);
    }
  }, []);

  useEffect(() => {
    // Save to local storage when changed
    if (activeMailboxId) {
      localStorage.setItem("activeMailboxId", activeMailboxId);
    } else {
      localStorage.removeItem("activeMailboxId");
    }
  }, [activeMailboxId]);

  return (
    <MailboxContext.Provider value={{ activeMailboxId, setActiveMailboxId }}>
      {children}
    </MailboxContext.Provider>
  );
}

export function useMailbox() {
  const context = useContext(MailboxContext);
  if (context === undefined) {
    throw new Error("useMailbox must be used within a MailboxProvider");
  }
  return context;
}
