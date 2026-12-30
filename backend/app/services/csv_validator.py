
import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


FILE_CONFIGS = {
    "SOURCE": {
        "columns": [
            "journal_id",
            "voucher_ref",
            "posting_date",
            "ledger_code",
            "ledger_name",
            "memo",
            "debit",
            "credit",
            "currency",
        ],
        "journal_id": "journal_id",
        "reference": "voucher_ref",
        "date": "posting_date",
        "account_code": "ledger_code",
        "account_name": "ledger_name",
        "debit": "debit",
        "credit": "credit",
    },
    "TARGET": {
        "columns": [
            "entry_id",
            "document_no",
            "posting_date",
            "account_number",
            "account_title",
            "narrative",
            "debit_value",
            "credit_value",
            "currency",
        ],
        "journal_id": "entry_id",
        "reference": "document_no",
        "date": "posting_date",
        "account_code": "account_number",
        "account_name": "account_title",
        "debit": "debit_value",
        "credit": "credit_value",
    },
}


def validate_csv(file_path: str | Path, file_type: str) -> dict:
    file_type = file_type.upper()

    if file_type not in FILE_CONFIGS:
        raise ValueError("file_type must be SOURCE or TARGET")

    config = FILE_CONFIGS[file_type]

    result = {
        "file_type": file_type,
        "is_valid": False,
        "total_rows": 0,
        "error_count": 0,
        "warning_count": 0,
        "errors": [],
        "warnings": [],
    }

    def add_error(row_number, code, message):
        result["errors"].append({
            "row": row_number,
            "code": code,
            "message": message,
        })

    def add_warning(row_number, code, message):
        result["warnings"].append({
            "row": row_number,
            "code": code,
            "message": message,
        })

    path = Path(file_path)

    try:
        with path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as csv_file:

            reader = csv.DictReader(csv_file)

            if not reader.fieldnames:
                add_error(1, "EMPTY_FILE", "CSV file has no header.")
            else:
                missing_columns = [
                    column
                    for column in config["columns"]
                    if column not in reader.fieldnames
                ]

                if missing_columns:
                    add_error(
                        1,
                        "MISSING_COLUMNS",
                        f"Missing columns: {', '.join(missing_columns)}",
                    )
                else:
                    extra_columns = [
                        column
                        for column in reader.fieldnames
                        if column not in config["columns"]
                    ]

                    if extra_columns:
                        add_warning(
                            1,
                            "EXTRA_COLUMNS",
                            f"Unexpected columns: {', '.join(extra_columns)}",
                        )

                    seen_lines = {}
                    journal_totals = {}
                    invalid_amount_journals = set()

                    for row_number, row in enumerate(reader, start=2):
                        if row is None:
                            continue

                        result["total_rows"] += 1

                        values = {
                            column: (row.get(column) or "").strip()
                            for column in config["columns"]
                        }

                        journal_id = values[config["journal_id"]]

                        # Check required text fields.
                        required_fields = [
                            config["journal_id"],
                            config["reference"],
                            config["date"],
                            config["account_code"],
                            config["account_name"],
                            "currency",
                        ]

                        for field in required_fields:
                            if not values[field]:
                                add_error(
                                    row_number,
                                    "MISSING_VALUE",
                                    f"{field} cannot be empty.",
                                )

                        # Check date format.
                        date_value = values[config["date"]]

                        if date_value:
                            try:
                                parsed_date = datetime.strptime(
                                    date_value, "%Y-%m-%d"
                                )

                                if parsed_date.strftime("%Y-%m-%d") != date_value:
                                    raise ValueError("Invalid date format.")

                            except ValueError:
                                add_error(
                                    row_number,
                                    "INVALID_DATE",
                                    "Date must use YYYY-MM-DD format.",
                                )

                        # Check debit and credit amounts.
                        amount_values = {}

                        for amount_name in ("debit", "credit"):
                            field = config[amount_name]
                            raw_value = values[field]

                            try:
                                amount = Decimal(raw_value)

                                if not amount.is_finite():
                                    raise InvalidOperation

                                if amount < 0:
                                    add_error(
                                        row_number,
                                        "NEGATIVE_AMOUNT",
                                        f"{field} cannot be negative.",
                                    )
                                    invalid_amount_journals.add(journal_id)

                                amount_values[amount_name] = amount

                            except (InvalidOperation, ValueError):
                                add_error(
                                    row_number,
                                    "INVALID_AMOUNT",
                                    f"{field} must contain a valid number.",
                                )
                                invalid_amount_journals.add(journal_id)

                        # Check that a line has a debit or credit.
                        if len(amount_values) == 2:
                            debit = amount_values["debit"]
                            credit = amount_values["credit"]

                            if debit == 0 and credit == 0:
                                add_error(
                                    row_number,
                                    "ZERO_AMOUNT",
                                    "Both debit and credit cannot be zero.",
                                )

                            if debit > 0 and credit > 0:
                                add_error(
                                    row_number,
                                    "BOTH_SIDES_AMOUNT",
                                    "A line cannot have both debit and credit amounts.",
                                )

                            if debit >= 0 and credit >= 0 and journal_id:
                                if journal_id not in journal_totals:
                                    journal_totals[journal_id] = [
                                        Decimal("0"),
                                        Decimal("0"),
                                    ]

                                journal_totals[journal_id][0] += debit
                                journal_totals[journal_id][1] += credit

                        # Detect exact duplicate transaction lines.
                        line_key = tuple(
                            values[column]
                            for column in config["columns"]
                        )

                        if line_key in seen_lines:
                            add_warning(
                                row_number,
                                "DUPLICATE_LINE",
                                f"Duplicate of row {seen_lines[line_key]}.",
                            )
                        else:
                            seen_lines[line_key] = row_number

                    # Check journal debit and credit totals.
                    for journal_id, totals in journal_totals.items():
                        if journal_id in invalid_amount_journals:
                            continue

                        total_debit, total_credit = totals

                        if total_debit != total_credit:
                            add_error(
                                None,
                                "UNBALANCED_JOURNAL",
                                (
                                    f"Journal {journal_id}: "
                                    f"debit={total_debit}, "
                                    f"credit={total_credit}."
                                ),
                            )

                    if result["total_rows"] == 0:
                        add_error(
                            None,
                            "NO_DATA_ROWS",
                            "CSV contains a header but no data rows.",
                        )

    except (OSError, csv.Error) as exc:
        add_error(None, "FILE_READ_ERROR", str(exc))

    result["error_count"] = len(result["errors"])
    result["warning_count"] = len(result["warnings"])
    result["is_valid"] = result["error_count"] == 0

    return result
