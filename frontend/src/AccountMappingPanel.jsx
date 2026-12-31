import { useEffect, useState } from "react";

const API = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1")
  .replace(/\/+$/, "");

async function readResponse(response) {
  const text = await response.text();
  let data = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text || "Unexpected server response." };
  }
  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || `Request failed (${response.status})`),
    );
  }
  return data;
}

export default function AccountMappingPanel({ runId, readOnly = false }) {
  const [data, setData] = useState(null);
  const [drafts, setDrafts] = useState({});
  const [loading, setLoading] = useState(true);
  const [savingCode, setSavingCode] = useState("");
  const [suggesting, setSuggesting] = useState(false);
  const [suggestions, setSuggestions] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function loadMappings() {
      try {
        const response = await window.fetch(
          `${API}/reconciliation-runs/${runId}/account-mappings`,
        );
        const result = await readResponse(response);
        if (!cancelled) {
          setData(result);
          setDrafts(Object.fromEntries(
            result.source_accounts.map((item) => [
              item.source_account_code,
              item.target_account_code || "",
            ]),
          ));
          setError("");
        }
      } catch (requestError) {
        if (!cancelled) setError(requestError.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadMappings();
    return () => {
      cancelled = true;
    };
  }, [runId]);

  async function generateSuggestions() {
    setSuggesting(true);
    setError("");
    setNotice("");
    setSuggestions(null);
    try {
      const response = await window.fetch(
        `${API}/reconciliation-runs/${runId}/account-mapping-suggestions`,
        { method: "POST" },
      );
      const result = await readResponse(response);
      setSuggestions(result);
      setNotice(`AI suggestions generated with ${result.model}. No mappings were saved.`);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSuggesting(false);
    }
  }

  function applySuggestion(suggestion) {
    if (!suggestion.suggested_target_account_code) return;
    setDrafts((current) => ({
      ...current,
      [suggestion.source_account_code]: suggestion.suggested_target_account_code,
    }));
    setNotice(
      `Suggestion selected for SOURCE ${suggestion.source_account_code}. Review it and click Save mapping to confirm.`,
    );
    setError("");
  }

  async function saveMapping(sourceCode) {
    const targetCode = drafts[sourceCode];
    if (!targetCode) {
      setError(`Select a TARGET account for SOURCE ${sourceCode} before saving.`);
      setNotice("");
      return;
    }

    setSavingCode(sourceCode);
    setError("");
    setNotice("");
    try {
      const response = await window.fetch(
        `${API}/reconciliation-runs/${runId}/account-mappings`,
        {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            source_account_code: sourceCode,
            target_account_code: targetCode,
          }),
        },
      );
      const result = await readResponse(response);
      setData(result);
      setDrafts(Object.fromEntries(
        result.source_accounts.map((item) => [
          item.source_account_code,
          item.target_account_code || "",
        ]),
      ));
      setNotice(
        `SOURCE ${sourceCode} → TARGET ${targetCode} saved. ${result.mapped_count}/${result.source_accounts.length} mappings confirmed.`,
      );
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setSavingCode("");
    }
  }

  return (
    <section className="panel account-mapping-panel">
      <div className="section-heading">
        <div>
          <span className="step-number">03</span>
          <h2>Account mapping</h2>
        </div>
        <span className="section-description">
          Match legacy accounts to target-system accounts before reconciliation.
        </span>
      </div>

      {loading && <p className="inline-notice">Loading accounts...</p>}
      {error && <div className="message message-error" role="alert">{error}</div>}
      {notice && <div className="message message-success" role="status">{notice}</div>}

      {data && (
        <>
          <div className="inline-notice">
            Confirmed mappings: <strong>{data.mapped_count}</strong> / {data.source_accounts.length}
            {data.all_mapped ? " — all SOURCE accounts are mapped." : ` — ${data.unmapped_count} still need mapping.`}
          </div>

          {!readOnly && (
            <div className="ai-suggestion-controls">
              <button
                className="button button-primary"
                type="button"
                disabled={suggesting || savingCode !== "" || loading}
                onClick={generateSuggestions}
              >
                {suggesting ? "Generating AI suggestions..." : "Generate AI suggestions"}
              </button>
              <span className="muted-note">
                Local Ollama model · Suggestions require human review and are not saved automatically.
              </span>
            </div>
          )}

          {suggestions && (
            <div className="ai-suggestions-panel">
              <div className="table-heading">
                <h3>AI mapping suggestions</h3>
                <span>{suggestions.suggestions.length} suggestions · {suggestions.model}</span>
              </div>
              <p className="muted-note">
                Model-estimated suitability scores are not calibrated probabilities or proof of accounting equivalence.
                Select a suggestion to fill the target dropdown; you must still review and save it yourself.
              </p>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>SOURCE account</th>
                      <th>Suggested TARGET</th>
                      <th>Model score</th>
                      <th>Reasoning</th>
                      <th>Review</th>
                    </tr>
                  </thead>
                  <tbody>
                    {suggestions.suggestions.map((item) => (
                      <tr key={item.source_account_code}>
                        <td>
                          <strong>{item.source_account_code}</strong>
                          <div className="muted-note">{item.source_account_name || "No name"}</div>
                        </td>
                        <td>
                          {item.suggested_target_account_code ? (
                            <>
                              <strong>{item.suggested_target_account_code}</strong>
                              <div className="muted-note">{item.suggested_target_account_name || "No name"}</div>
                            </>
                          ) : "No reliable suggestion"}
                        </td>
                        <td>{Math.round(item.confidence * 100)}%</td>
                        <td>{item.reasoning}</td>
                        <td>
                          <button
                            className="button button-secondary"
                            type="button"
                            disabled={readOnly || !item.suggested_target_account_code || savingCode !== ""}
                            onClick={() => applySuggestion(item)}
                          >
                            Use suggestion
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="muted-note">{suggestions.note}</p>
            </div>
          )}

          {data.source_accounts.length === 0 ? (
            <p className="inline-notice">No SOURCE accounts were found in the uploaded file.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>SOURCE account</th>
                    <th>TARGET account</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {data.source_accounts.map((account) => {
                    const selectedTarget = drafts[account.source_account_code] || "";
                    const unchanged = (
                      selectedTarget === (account.target_account_code || "")
                      && account.status === "CONFIRMED"
                    );
                    return (
                      <tr key={account.source_account_code}>
                        <td>
                          <strong>{account.source_account_code}</strong>
                          <div className="muted-note">{account.source_account_name || "No name"}</div>
                        </td>
                        <td>
                          <select
                            value={selectedTarget}
                            disabled={readOnly || savingCode !== ""}
                            onChange={(event) => setDrafts((current) => ({
                              ...current,
                              [account.source_account_code]: event.target.value,
                            }))}
                          >
                            <option value="">Select target account</option>
                            {data.target_accounts.map((target) => (
                              <option key={target.account_code} value={target.account_code}>
                                {target.account_code} — {target.account_name || "No name"}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td><StatusBadge status={account.status} /></td>
                        <td>
                          <button
                            className="button button-secondary"
                            type="button"
                            disabled={readOnly || savingCode !== "" || !selectedTarget || unchanged}
                            onClick={() => saveMapping(account.source_account_code)}
                          >
                            {savingCode === account.source_account_code
                              ? "Saving..."
                              : unchanged
                                ? "Saved"
                                : "Save mapping"}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {readOnly && <p className="muted-note">Mappings are locked because reconciliation results already exist for this run.</p>}
          {!readOnly && !data.all_mapped && (
            <p className="muted-note">
              Every SOURCE account must have a confirmed target mapping before reconciliation can run.
              Multiple SOURCE accounts may map to the same TARGET account.
            </p>
          )}
        </>
      )}
    </section>
  );
}

function StatusBadge({ status }) {
  const normalized = (status || "UNKNOWN").toLowerCase().replace(/[^a-z0-9_-]+/g, "-");
  return <span className={`status-badge status-${normalized}`}>{status || "UNKNOWN"}</span>;
}
