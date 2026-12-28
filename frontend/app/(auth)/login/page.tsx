import { Card } from "@/components/ui/Card";
import { LoginForm } from "@/features/identity/LoginForm";
import { t } from "@/lib/i18n";

export default function LoginPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 p-6">
      <div className="w-full max-w-md space-y-4">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-slate-900">{t("app.name")}</h1>
          <p className="text-sm text-slate-600">{t("app.tagline")}</p>
        </div>
        <Card title={t("login.title")}>
          <p className="mb-4 text-sm text-slate-600">{t("login.subtitle")}</p>
          <LoginForm />
        </Card>
      </div>
    </main>
  );
}
