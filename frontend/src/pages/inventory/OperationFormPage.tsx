import { FormEvent, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { api, newIdempotencyKey } from "../../api/client";
import { useProducts, useWarehouses } from "../../api/lookups";
import { OP_LABEL, qty, UNIT_LABEL, type Operation, type OperationType } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { Card, ErrorBox, PageHeader } from "../../components/ui";

type Line = { product_id: string; quantity: string };

export function OperationFormPage() {
  const { user } = useAuth();
  const whs = useWarehouses();
  const allWhs = useWarehouses(true);
  const products = useProducts();
  const [type, setType] = useState<OperationType>("RECEIPT");
  const [warehouse, setWarehouse] = useState("");
  const [target, setTarget] = useState("");
  const [documentNo, setDocumentNo] = useState("");
  const [reason, setReason] = useState("");
  const [lines, setLines] = useState<Line[]>([{ product_id: "", quantity: "" }]);
  const [error, setError] = useState<unknown>(null);
  const [done, setDone] = useState<Operation | null>(null);
  const [busy, setBusy] = useState(false);
  // один ключ на одну спробу проведення: повторне натискання не створить дубль
  const [idemKey, setIdemKey] = useState(newIdempotencyKey);

  const own = useMemo(
    () => whs.data?.filter((w) => user!.role === "ADMIN" || user!.warehouse_ids.includes(w.id)) ?? [],
    [whs.data, user],
  );
  const unitOf = (id: string) => UNIT_LABEL[products.data?.find((p) => String(p.id) === id)?.unit ?? ""] ?? "";

  function setLine(i: number, patch: Partial<Line>) {
    setLines(lines.map((l, j) => (j === i ? { ...l, ...patch } : l)));
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const op = await api<Operation>("/operations", {
        method: "POST",
        headers: { "Idempotency-Key": idemKey },
        body: {
          type,
          warehouse_id: Number(warehouse),
          target_warehouse_id: type === "TRANSFER" ? Number(target) : null,
          document_no: documentNo || null,
          reason: reason || null,
          lines: lines.filter((l) => l.product_id).map((l) => ({ product_id: Number(l.product_id), quantity: l.quantity })),
        },
      });
      setDone(op);
      setLines([{ product_id: "", quantity: "" }]);
      setDocumentNo("");
      setReason("");
      setIdemKey(newIdempotencyKey());
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title="Нова операція" subtitle="Надходження, списання або переміщення товарів" />
      {done && (
        <div className="success-box">
          {OP_LABEL[done.type]} №{done.id} проведено: {done.lines.map((l) => `${l.sku} × ${qty(l.quantity)}`).join(", ")}.{" "}
          <Link to="/operations">Журнал операцій</Link>
        </div>
      )}
      <Card>
        <form onSubmit={submit}>
          <div className="tabs" role="tablist">
            {(Object.keys(OP_LABEL) as OperationType[]).map((t) => (
              <button type="button" role="tab" aria-selected={type === t} key={t} className={type === t ? "tab active" : "tab"} onClick={() => setType(t)}>
                {OP_LABEL[t]}
              </button>
            ))}
          </div>
          <div className="form-grid">
            <label className="field">
              <span>{type === "TRANSFER" ? "Склад відправлення" : "Склад"}</span>
              <select value={warehouse} onChange={(e) => setWarehouse(e.target.value)} required>
                <option value="">Оберіть склад</option>
                {own.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
              </select>
            </label>
            {type === "TRANSFER" && (
              <label className="field">
                <span>Склад призначення</span>
                <select value={target} onChange={(e) => setTarget(e.target.value)} required>
                  <option value="">Оберіть склад</option>
                  {allWhs.data?.filter((w) => w.is_active && String(w.id) !== warehouse).map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
                </select>
              </label>
            )}
            <label className="field">
              <span>Номер документа</span>
              <input value={documentNo} onChange={(e) => setDocumentNo(e.target.value)} placeholder="ПН-245" />
            </label>
            {type === "WRITE_OFF" && (
              <label className="field">
                <span>Причина списання</span>
                <input value={reason} onChange={(e) => setReason(e.target.value)} required placeholder="Пошкодження, брак…" />
              </label>
            )}
          </div>
          <h3 style={{ margin: "6px 0 10px" }}>Товари</h3>
          {lines.map((l, i) => (
            <div className="line-row" key={i}>
              <label className="field">
                <span>Товар {i + 1}</span>
                <select value={l.product_id} onChange={(e) => setLine(i, { product_id: e.target.value })} required={i === 0}>
                  <option value="">Оберіть товар</option>
                  {products.data?.map((p) => <option key={p.id} value={p.id}>{p.sku} — {p.name}</option>)}
                </select>
              </label>
              <label className="field">
                <span>Кількість{l.product_id ? `, ${unitOf(l.product_id)}` : ""}</span>
                <input type="number" min="0" step="any" value={l.quantity} onChange={(e) => setLine(i, { quantity: e.target.value })} required={!!l.product_id} />
              </label>
              <button type="button" className="btn btn-ghost btn-sm" aria-label="Прибрати рядок" disabled={lines.length === 1} onClick={() => setLines(lines.filter((_, j) => j !== i))}>×</button>
            </div>
          ))}
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setLines([...lines, { product_id: "", quantity: "" }])}>+ Додати рядок</button>
          <div style={{ marginTop: 18 }}>
            <ErrorBox error={error} />
            <button className="btn btn-primary" disabled={busy}>{busy ? "Проведення…" : "Провести"}</button>
          </div>
        </form>
      </Card>
    </>
  );
}
