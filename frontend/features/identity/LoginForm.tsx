"use client";

// SCR-SHELL-02 login form: FR-003; INV-25/26; Sitemap §10.3 states.
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "@/lib/api-client";
import { t } from "@/lib/i18n";
import type { LoginResponse } from "@/lib/types";
import { Button } from "@/components/ui/Button";
import { ErrorMessage } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";

type Props = {
  submit?: (email: string, password: string) => Promise<void>;
  onSuccess?: () => void;
};

export function LoginForm({ submit, onSuccess }: Props) {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (submit) {
        await submit(email, password);
      } else {
        await apiFetch<LoginResponse>("/auth/login", {
          method: "POST",
          body: { email, password },
        });
        if (onSuccess) onSuccess();
        else router.push("/settings/workspace");
      }
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.code === "RATE_LIMITED" ? err.message : t("login.error"));
      } else {
        setError(t("login.networkError"));
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      <Input
        id="email"
        type="email"
        label={t("login.email")}
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        autoComplete="username"
        required
      />
      <Input
        id="password"
        type="password"
        label={t("login.password")}
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        autoComplete="current-password"
        required
      />
      {error ? <ErrorMessage text={error} /> : null}
      <Button type="submit" disabled={loading} className="w-full">
        {loading ? t("login.submitting") : t("login.submit")}
      </Button>
    </form>
  );
}
