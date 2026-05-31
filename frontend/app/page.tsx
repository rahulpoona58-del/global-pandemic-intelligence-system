"use client";

import React, { useState } from "react";
import LoginModal from "@/components/Auth/LoginModal";
import SituationRoom from "@/components/SituationRoom";

export default function Home() {
  const [token, setToken] = useState<string>("");
  const [operator, setOperator] = useState<{ role: string; email: string; name: string } | null>(null);

  // Success handler establishing operations data link
  const handleClearanceSuccess = (accessToken: string, role: string, email: string, name: string) => {
    setToken(accessToken);
    setOperator({ role, email, name });
  };

  return (
    <>
      {token ? (
        // Mount complete, coordinated Global Situation Room
        <SituationRoom token={token} />
      ) : (
        // Secure EOC operations screen under credentials login lock
        <LoginModal onLoginSuccess={handleClearanceSuccess} />
      )}
    </>
  );
}
