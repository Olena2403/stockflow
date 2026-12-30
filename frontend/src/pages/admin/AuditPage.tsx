import { api } from "../../api/client";
import { Badge, Card, ErrorBox, Loading, PageHeader, fmtDate, useData } from "../../components/ui";

interface AuditRow { id: number; created_at: string; user_name: string | null; action: string; path: string; status: number }

export function AuditPage() {
  const { data, error } = useData(() => api<AuditRow[]>("/audit"));
  return (
    <>
      <PageHeader title="Журнал дій" subtitle="Усі змінювальні запити до системи" />
      <Card>
        <ErrorBox error={error} />
        {!data ? <Loading /> : (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Час</th><th>Користувач</th><th>Дія</th><th>Шлях</th><th>Результат</th></tr></thead>
              <tbody>
                {data.map((a) => (
                  <tr key={a.id}>
                    <td>{fmtDate(a.created_at)}</td>
                    <td>{a.user_name ?? "—"}</td>
                    <td><code>{a.action}</code></td>
                    <td className="muted small">{a.path}</td>
                    <td><Badge tone={a.status < 300 ? "green" : a.status < 500 ? "amber" : "red"}>{a.status}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
