function formatAmount(value, currencyCode = "INR") {
  if (value === null || value === undefined) return "—";
  const amount = Number(value);
  if (!Number.isFinite(amount)) return String(value);

  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: currencyCode || "INR",
      maximumFractionDigits: 2,
    }).format(amount);
  } catch {
    return `${amount.toFixed(2)} ${currencyCode || ""}`.trim();
  }
}

function StatusBadge({ status }) {
  const normalized = (status || "UNKNOWN")
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, "-");

  return (
    <span className={`status-badge status-${normalized}`}>
      {status || "UNKNOWN"}
    </span>
  );
}

export default function AccountComparisonDetails({ results = [] }) {
  const documents = results
    .map((result) => ({
      ...result,
      comparisons: Array.isArray(result.details?.account_comparisons)
        ? result.details.account_comparisons
        : [],
    }))
    .filter((result) => result.comparisons.length > 0);

  if (results.length === 0) return null;

  return (
    <section className="table-section account-comparison-details">
      <div className="table-heading">
        <h3>Account-level comparisons</h3>
        <span>
          {documents.reduce((total, item) => total + item.comparisons.length, 0)} account comparisons
        </span>
      </div>

      {documents.length === 0 ? (
        <p className="inline-notice">
          Account-level comparison details are not available in these saved results.
        </p>
      ) : (
        documents.map((document) => (
          <div
            className="table-section"
            key={`${document.document_reference}-${document.journal_entry_id}`}
          >
            <div className="table-heading">
              <h3>Reference: {document.document_reference || "—"}</h3>
              <span>Journal: {document.journal_entry_id || "—"}</span>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>TARGET account</th>
                    <th>SOURCE accounts</th>
                    <th>SOURCE debit</th>
                    <th>TARGET debit</th>
                    <th>Debit difference</th>
                    <th>SOURCE credit</th>
                    <th>TARGET credit</th>
                    <th>Credit difference</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {document.comparisons.map((comparison) => (
                    <tr key={`${document.document_reference}-${comparison.target_account_code}`}>
                      <td className="code-cell">{comparison.target_account_code || "—"}</td>
                      <td>{(comparison.source_account_codes || []).join(", ") || "—"}</td>
                      <td>{formatAmount(comparison.source_total_debit, document.currency_code)}</td>
                      <td>{formatAmount(comparison.target_total_debit, document.currency_code)}</td>
                      <td>{formatAmount(comparison.debit_difference, document.currency_code)}</td>
                      <td>{formatAmount(comparison.source_total_credit, document.currency_code)}</td>
                      <td>{formatAmount(comparison.target_total_credit, document.currency_code)}</td>
                      <td>{formatAmount(comparison.credit_difference, document.currency_code)}</td>
                      <td><StatusBadge status={comparison.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))
      )}
    </section>
  );
}
