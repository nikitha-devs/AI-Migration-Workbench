
import { useState } from "react";
import "./App.css";
import AccountMappingPanel from "./AccountMappingPanel.jsx";
import AccountComparisonDetails from "./AccountComparisonDetails.jsx";

const API =
  (import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:8000/api/v1").replace(/\/+$/, "");

const MAX_FILE_SIZE = 10 * 1024 * 1024;

async function apiRequest(path, options = {}) {
  let response;

  try {
    response = await fetch(`${API}${path}`, options);
  } catch {
    throw new Error(
      "Cannot connect to the backend. Make sure FastAPI is running on port 8000.",
    );
  }

  const text = await response.text();
  let data = {};

  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text || "Unexpected server response." };
  }

  if (!response.ok) {
    const detail = data.detail;

    const message =
      typeof detail === "string"
        ? detail
        : detail
          ? JSON.stringify(detail)
          : `Request failed (${response.status})`;

    throw new Error(message);
  }

  return data;
}

function formatAmount(value, currency = "INR") {
  if (value === null || value === undefined) {
    return "\u2014";
  }

  const amount = Number(value);

  if (!Number.isFinite(amount)) {
    return String(value);
  }

  try {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: currency || "INR",
      maximumFractionDigits: 2,
    }).format(amount);
  } catch {
    return amount.toLocaleString("en-IN", {
      maximumFractionDigits: 2,
    });
  }
}

function StatusBadge({ status }) {
  const label = status || "UNKNOWN";

  const normalized = label
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, "-");

  return (
    <span className={`status-badge status-${normalized}`}>
      {label}
    </span>
  );
}

function App() {
  const [runId, setRunId] = useState(null);
  const [runIdInput, setRunIdInput] = useState("");

  const [files, setFiles] = useState({
    SOURCE: null,
    TARGET: null,
  });

  // Store the actual upload records returned by FastAPI.
  const [uploadedFiles, setUploadedFiles] = useState({
    SOURCE: null,
    TARGET: null,
  });

  const [validation, setValidation] = useState(null);
  const [findings, setFindings] = useState([]);
  const [reconciliation, setReconciliation] = useState(null);

  const [loading, setLoading] = useState(false);
  const [activeAction, setActiveAction] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  function clearMessages() {
    setError("");
    setSuccess("");
  }

  function resetWorkflow() {
    setFiles({
      SOURCE: null,
      TARGET: null,
    });

    setUploadedFiles({
      SOURCE: null,
      TARGET: null,
    });

    setValidation(null);
    setFindings([]);
    setReconciliation(null);
  }

  async function createRun() {
    clearMessages();
    setLoading(true);
    setActiveAction("create");

    try {
      const data = await apiRequest("/reconciliation-runs", {
        method: "POST",
      });

      resetWorkflow();

      setRunId(data.run_id);
      setRunIdInput(String(data.run_id));

      setSuccess(
        `Reconciliation run #${data.run_id} created successfully.`,
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setActiveAction("");
    }
  }

  async function loadExistingRun() {
    clearMessages();

    const id = Number(runIdInput);

    if (!Number.isInteger(id) || id <= 0) {
      setError("Enter a valid positive run ID.");
      return;
    }

    setLoading(true);
    setActiveAction("load");

    try {
      // Retrieve files already uploaded for this run.
      const fileRecords = await apiRequest(
        `/reconciliation-runs/${id}/files`,
      );

      const restoredFiles = {
        SOURCE:
          fileRecords.find((file) => file.file_type === "SOURCE") || null,
        TARGET:
          fileRecords.find((file) => file.file_type === "TARGET") || null,
      };

      // Retrieve saved findings and reconciliation results.
      const [findingsData, resultsData] = await Promise.all([
        apiRequest(
          `/reconciliation-runs/${id}/validation-results`,
        ),
        apiRequest(
          `/reconciliation-runs/${id}/results`,
        ),
      ]);

      // Recalculate validation status when both files exist.
      let validationData = null;
      let validationLoadError = "";

      if (restoredFiles.SOURCE && restoredFiles.TARGET) {
        try {
          validationData = await apiRequest(
            `/reconciliation-runs/${id}/validation`,
          );
        } catch (err) {
          validationLoadError = err.message;
        }
      }

      setRunId(id);
      setRunIdInput(String(id));

      setFiles({
        SOURCE: null,
        TARGET: null,
      });

      setUploadedFiles(restoredFiles);
      setValidation(validationData);
      setFindings(findingsData.findings || []);
      setReconciliation(resultsData);

      setSuccess(`Run #${id} loaded successfully.`);

      if (validationLoadError) {
        setError(
          `Run loaded, but validation could not be restored: ${validationLoadError}`,
        );
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setActiveAction("");
    }
  }

  function selectFile(fileType, file) {
    clearMessages();

    if (uploadedFiles[fileType]) {
      setError(
        `${fileType} has already been uploaded. Create a new run to replace it.`,
      );
      return;
    }

    if (file && !file.name.toLowerCase().endsWith(".csv")) {
      setError("Only CSV files are supported.");
      return;
    }

    if (file && file.size > MAX_FILE_SIZE) {
      setError("CSV file cannot exceed 10 MB.");
      return;
    }

    setFiles((current) => ({
      ...current,
      [fileType]: file,
    }));
  }

  async function uploadFile(fileType) {
    clearMessages();

    if (!runId) {
      setError("Create or load a reconciliation run first.");
      return;
    }

    const file = files[fileType];

    if (!file) {
      setError(`Select a ${fileType} CSV file first.`);
      return;
    }

    if (uploadedFiles[fileType]) {
      setError(`${fileType} has already been uploaded for this run.`);
      return;
    }

    const formData = new FormData();

    formData.append("file_type", fileType);
    formData.append("file", file);

    setLoading(true);
    setActiveAction(`upload-${fileType}`);

    try {
      const uploadedRecord = await apiRequest(
        `/reconciliation-runs/${runId}/files`,
        {
          method: "POST",
          body: formData,
        },
      );

      setUploadedFiles((current) => ({
        ...current,
        [fileType]: uploadedRecord,
      }));

      setValidation(null);
      setFindings([]);
      setReconciliation(null);

      setSuccess(`${fileType} file uploaded successfully.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setActiveAction("");
    }
  }

  async function validateFiles() {
    clearMessages();

    if (!runId) {
      setError("Create or load a reconciliation run first.");
      return;
    }

    if (!uploadedFiles.SOURCE || !uploadedFiles.TARGET) {
      setError("Upload both SOURCE and TARGET files first.");
      return;
    }

    setLoading(true);
    setActiveAction("validate");

    try {
      const validationData = await apiRequest(
        `/reconciliation-runs/${runId}/validate`,
        {
          method: "POST",
        },
      );

      const findingsData = await apiRequest(
        `/reconciliation-runs/${runId}/validation-results`,
      );

      setValidation(validationData);
      setFindings(findingsData.findings || []);
      setReconciliation(null);

      if (validationData.ready_for_reconciliation) {
        setSuccess(
          "Validation completed. Both files are ready for reconciliation.",
        );
      } else {
        setSuccess(
          "Validation completed. Correct the reported errors before reconciliation.",
        );
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setActiveAction("");
    }
  }

  async function executeReconciliation() {
    clearMessages();

    if (!runId) {
      setError("Create or load a reconciliation run first.");
      return;
    }

    if (!validation?.ready_for_reconciliation) {
      setError("Successful validation is required before reconciliation.");
      return;
    }

    if (reconciliation?.results?.length > 0) {
      setError("This run has already been reconciled.");
      return;
    }

    setLoading(true);
    setActiveAction("reconcile");

    try {
      // POST already returns the complete execution summary and results.
      const results = await apiRequest(
        `/reconciliation-runs/${runId}/reconcile`,
        {
          method: "POST",
        },
      );

      setReconciliation(results);

      setSuccess("Reconciliation completed and results saved.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setActiveAction("");
    }
  }

  async function loadSavedResults() {
    clearMessages();

    if (!runId) {
      setError("Create or load a reconciliation run first.");
      return;
    }

    setLoading(true);
    setActiveAction("results");

    try {
      const results = await apiRequest(
        `/reconciliation-runs/${runId}/results`,
      );

      setReconciliation(results);
      setSuccess("Saved reconciliation results loaded.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setActiveAction("");
    }
  }

  const readyToReconcile =
    validation?.ready_for_reconciliation === true;

  const alreadyReconciled =
    (reconciliation?.results?.length || 0) > 0;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">MW</div>

          <div>
            <div className="brand-name">
              Migration Workbench
            </div>

            <div className="brand-caption">
              Financial data reconciliation
            </div>
          </div>
        </div>

        <div className="connection-indicator">
          <span className="connection-dot" />
          API workspace
        </div>
      </header>

      <main className="main-content">
        <section className="hero">
          <div>
            <p className="eyebrow">
              FINANCIAL DATA OPERATIONS
            </p>

            <h1>Reconciliation workspace</h1>

            <p className="hero-description">
              Compare legacy and target ledger data, review validation
              findings, and track reconciliation results in one workspace.
            </p>
          </div>

          <div className="run-card">
            <span className="run-label">CURRENT RUN</span>

            <strong>
              {runId ? `#${runId}` : "Not created"}
            </strong>

            <span className="run-subtitle">
              {runId
                ? "Workspace selected"
                : "Create a run to begin"}
            </span>
          </div>
        </section>

        {error && (
          <div className="message message-error" role="alert">
            <strong>Action failed</strong>
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div className="message message-success" role="status">
            <strong>Success</strong>
            <span>{success}</span>
          </div>
        )}

        {/* STEP 01: RUN */}
        <section className="panel run-panel">
          <div className="section-heading">
            <div>
              <span className="step-number">01</span>
              <h2>Reconciliation run</h2>
            </div>

            <span className="section-description">
              Create a new run or open an existing one.
            </span>
          </div>

          <div className="run-controls">
            <button
              className="button button-primary"
              onClick={createRun}
              disabled={loading}
            >
              {activeAction === "create"
                ? "Creating..."
                : "+ Create new run"}
            </button>

            <div className="existing-run-control">
              <input
                type="number"
                min="1"
                placeholder="Enter existing run ID"
                value={runIdInput}
                onChange={(event) =>
                  setRunIdInput(event.target.value)
                }
                disabled={loading}
              />

              <button
                className="button button-secondary"
                onClick={loadExistingRun}
                disabled={loading}
              >
                {activeAction === "load"
                  ? "Loading..."
                  : "Open run"}
              </button>
            </div>
          </div>
        </section>

        {/* STEP 02: UPLOAD */}
        <section className="panel">
          <div className="section-heading">
            <div>
              <span className="step-number">02</span>
              <h2>Upload ledger files</h2>
            </div>

            <span className="section-description">
              Upload the old and new system CSV files.
            </span>
          </div>

          {!runId && (
            <p className="inline-notice">
              Create a reconciliation run before uploading files.
            </p>
          )}

          <div className="upload-grid">
            {["SOURCE", "TARGET"].map((type) => {
              const isUploaded = Boolean(uploadedFiles[type]);

              const displayedFilename =
                files[type]?.name ||
                uploadedFiles[type]?.original_filename ||
                "Choose a CSV file";

              return (
                <div className="upload-card" key={type}>
                  <div className="upload-card-header">
                    <div>
                      <span className="file-type-label">
                        {type}
                      </span>

                      <h3>
                        {type === "SOURCE"
                          ? "Legacy system"
                          : "Target system"}
                      </h3>
                    </div>

                    <StatusBadge
                      status={isUploaded ? "UPLOADED" : "PENDING"}
                    />
                  </div>

                  <label className="file-picker">
                    <span className="file-picker-icon">
                      {"\u2191"}
                    </span>

                    <span>{displayedFilename}</span>

                    <input
                      type="file"
                      accept=".csv,text/csv"
                      disabled={
                        !runId || loading || isUploaded
                      }
                      onChange={(event) => {
                        selectFile(
                          type,
                          event.target.files?.[0] || null,
                        );

                        event.target.value = "";
                      }}
                    />
                  </label>

                  <p className="file-help">
                    CSV format {"\u00B7"} Maximum file size 10 MB
                  </p>

                  <button
                    className="button button-secondary upload-button"
                    disabled={
                      !runId ||
                      !files[type] ||
                      isUploaded ||
                      loading
                    }
                    onClick={() => uploadFile(type)}
                  >
                    {activeAction === `upload-${type}`
                      ? "Uploading..."
                      : isUploaded
                        ? "Uploaded"
                        : `Upload ${type}`}
                  </button>
                </div>
              );
            })}
          </div>
        </section>

        {/* Account mapping must be completed before reconciliation. */}
        {runId && uploadedFiles.SOURCE && uploadedFiles.TARGET && (
          <AccountMappingPanel
            key={runId}
            runId={runId}
            readOnly={alreadyReconciled}
          />
        )}
        {/* STEP 04: VALIDATION */}
        <section className="panel">
          <div className="section-heading">
            <div>
              <span className="step-number">04</span>
              <h2>Validate CSV files</h2>
            </div>

            <span className="section-description">
              Check file structure and ledger data before comparison.
            </span>
          </div>

          <div className="action-row">
            <button
              className="button button-primary"
              disabled={
                !runId ||
                !uploadedFiles.SOURCE ||
                !uploadedFiles.TARGET ||
                loading
              }
              onClick={validateFiles}
            >
              {activeAction === "validate"
                ? "Validating..."
                : "Validate both files"}
            </button>

            {validation && (
              <StatusBadge
                status={
                  validation.ready_for_reconciliation
                    ? "READY"
                    : "REVIEW REQUIRED"
                }
              />
            )}
          </div>

          {validation && (
            <div className="validation-grid">
              {[validation.source, validation.target].map(
                (report) => (
                  <div
                    className="validation-card"
                    key={report.file_type}
                  >
                    <div className="validation-card-heading">
                      <h3>{report.file_type}</h3>

                      <StatusBadge
                        status={
                          report.is_valid ? "VALID" : "INVALID"
                        }
                      />
                    </div>

                    <div className="mini-stat-grid">
                      <div>
                        <strong>{report.total_rows}</strong>
                        <span>Rows</span>
                      </div>

                      <div>
                        <strong>{report.error_count}</strong>
                        <span>Errors</span>
                      </div>

                      <div>
                        <strong>{report.warning_count}</strong>
                        <span>Warnings</span>
                      </div>
                    </div>
                  </div>
                ),
              )}
            </div>
          )}

          {findings.length > 0 && (
            <div className="table-section">
              <div className="table-heading">
                <h3>Saved validation findings</h3>
                <span>{findings.length} findings</span>
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>File</th>
                      <th>Line</th>
                      <th>Issue</th>
                      <th>Message</th>
                      <th>Severity</th>
                    </tr>
                  </thead>

                  <tbody>
                    {findings.map((finding) => (
                      <tr
                        key={finding.validation_result_id}
                      >
                        <td>{finding.original_filename}</td>

                        <td>
                          {finding.line_number ?? "\u2014"}
                        </td>

                        <td className="code-cell">
                          {finding.issue_code}
                        </td>

                        <td>{finding.message}</td>

                        <td>
                          <StatusBadge
                            status={
                              finding.status === "FAIL"
                                ? "ERROR"
                                : "WARNING"
                            }
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {validation && findings.length === 0 && (
            <p className="inline-notice">
              No validation findings were saved for this run.
            </p>
          )}
        </section>

        {/* STEP 05: RECONCILIATION */}
        <section className="panel">
          <div className="section-heading">
            <div>
              <span className="step-number">05</span>
              <h2>Reconcile ledger data</h2>
            </div>

            <span className="section-description">
              Compare journal entries between SOURCE and TARGET.
            </span>
          </div>

          <div className="action-row">
            <button
              className="button button-primary"
              disabled={
                !readyToReconcile ||
                alreadyReconciled ||
                loading
              }
              onClick={executeReconciliation}
            >
              {activeAction === "reconcile"
                ? "Reconciling..."
                : alreadyReconciled
                  ? "Already reconciled"
                  : "Run reconciliation"}
            </button>

            <button
              className="button button-secondary"
              disabled={!runId || loading}
              onClick={loadSavedResults}
            >
              {activeAction === "results"
                ? "Loading..."
                : "Load saved results"}
            </button>

            {!readyToReconcile && !alreadyReconciled && (
              <span className="muted-note">
                Successful validation is required.
              </span>
            )}
          </div>

          {reconciliation && (
            <div className="results-section">
              <AccountComparisonDetails results={reconciliation.results || []} />
              <div className="results-summary">
                <div className="result-summary-card">
                  <span>Total documents</span>
                  <strong>
                    {reconciliation.total_documents}
                  </strong>
                </div>

                <div className="result-summary-card">
                  <span>Passed</span>
                  <strong>{reconciliation.pass_count}</strong>
                </div>

                <div className="result-summary-card">
                  <span>Failed</span>
                  <strong>{reconciliation.fail_count}</strong>
                </div>

                <div className="result-summary-card">
                  <span>Needs review</span>
                  <strong>
                    {reconciliation.needs_review_count}
                  </strong>
                </div>

                <div className="result-summary-card">
                  <span>Missing in source</span>
                  <strong>
                    {reconciliation.missing_in_source_count}
                  </strong>
                </div>

                <div className="result-summary-card">
                  <span>Missing in target</span>
                  <strong>
                    {reconciliation.missing_in_target_count}
                  </strong>
                </div>
              </div>

              <div className="table-section">
                <div className="table-heading">
                  <h3>Reconciliation results</h3>

                  <span>
                    {reconciliation.results?.length || 0} records
                  </span>
                </div>

                {reconciliation.results?.length > 0 ? (
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Journal ID</th>
                          <th>Reference</th>
                          <th>Source debit</th>
                          <th>Target debit</th>
                          <th>Debit difference</th>
                          <th>Credit difference</th>
                          <th>Status</th>
                        </tr>
                      </thead>

                      <tbody>
                        {reconciliation.results.map((item) => (
                          <tr
                            key={
                              item.reconciliation_result_id ??
                              `${item.journal_entry_id}-${item.document_reference}`
                            }
                          >
                            <td className="code-cell">
                              {item.journal_entry_id}
                            </td>

                            <td>
                              {item.document_reference || "\u2014"}
                            </td>

                            <td>
                              {formatAmount(
                                item.source_total_debit,
                                item.currency_code,
                              )}
                            </td>

                            <td>
                              {formatAmount(
                                item.target_total_debit,
                                item.currency_code,
                              )}
                            </td>

                            <td>
                              {formatAmount(
                                item.debit_difference,
                                item.currency_code,
                              )}
                            </td>

                            <td>
                              {formatAmount(
                                item.credit_difference,
                                item.currency_code,
                              )}
                            </td>

                            <td>
                              <StatusBadge status={item.status} />
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="inline-notice">
                    No saved reconciliation results are available for
                    this run yet.
                  </p>
                )}
              </div>
            </div>
          )}
        </section>

        <footer className="footer">
          <span>AI Migration Workbench</span>
          <span>Financial reconciliation workspace</span>
        </footer>
      </main>
    </div>
  );
}

export default App;
