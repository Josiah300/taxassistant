"use client";

import { useState } from "react";
import { verifyApiKey, setStoredApiKey } from "@/lib/api";

interface LoginScreenProps {
  onAuthenticated: () => void;
}

export default function LoginScreen({ onAuthenticated }: LoginScreenProps) {
  const [key, setKey] = useState("");
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!key.trim()) return;

    setChecking(true);
    setError("");

    const valid = await verifyApiKey(key.trim());
    if (valid) {
      setStoredApiKey(key.trim());
      onAuthenticated();
    } else {
      setError("Invalid API key. Please try again.");
    }
    setChecking(false);
  };

  return (
    <div className="flex h-screen items-center justify-center bg-black">
      <div className="w-full max-w-md rounded-2xl border border-gray-800 bg-gray-900 p-8">
        <h1 className="text-2xl font-bold text-white mb-1">TaxAssistant</h1>
        <p className="text-sm text-gray-500 mb-6">
          Enter your API key to access the system.
        </p>

        <form onSubmit={handleSubmit}>
          <input
            type="password"
            value={key}
            onChange={(e) => setKey(e.target.value)}
            placeholder="API key"
            className="w-full rounded-xl border border-gray-700 bg-gray-800 px-4 py-3 text-sm text-gray-100 placeholder-gray-500 focus:border-yellow-600 focus:outline-none mb-4"
            autoFocus
          />

          {error && (
            <p className="text-sm text-red-400 mb-4">{error}</p>
          )}

          <button
            type="submit"
            disabled={checking || !key.trim()}
            className="w-full rounded-xl bg-yellow-600 px-6 py-3 text-sm font-medium text-black hover:bg-yellow-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            {checking ? "Verifying..." : "Sign In"}
          </button>
        </form>
      </div>
    </div>
  );
}
