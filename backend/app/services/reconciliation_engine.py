import csv
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.services.csv_validator import FILE_CONFIGS


ZERO = Decimal("0.00")


def read_grouped_transactions(file_path: str | Path, file_type: str):
    file_type = file_type.upper()

    if file_type not in FILE_CONFIGS:
        raise ValueError("file_type must be SOURCE or TARGET")

    config = FILE_CONFIGS[file_type]
    grouped = defaultdict(list)
    seen_lines = {}

    with Path(file_path).open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:
        reader = csv.DictReader(csv_file)

        if not reader.fieldnames:
            raise ValueError(f"{file_type} CSV has no header.")

        missing_columns = [
            column
            for column in config["columns"]
            if column not in reader.fieldnames
        ]

        if missing_columns:
            raise ValueError(
                f"{file_type} CSV is missing required columns."
            )

        for row_number, row in enumerate(reader, start=2):
            values = {
                column: (row.get(column) or "").strip()
                for column in config["columns"]
            }

            reference = values[config["reference"]]

            if not reference:
                raise ValueError(
                    f"{file_type} row {row_number} has no document reference."
                )

            try:
                debit = Decimal(values[config["debit"]])
                credit = Decimal(values[config["credit"]])

                if not debit.is_finite() or not credit.is_finite():
                    raise InvalidOperation

            except (InvalidOperation, ValueError):
                raise ValueError(
                    f"{file_type} row {row_number} has an invalid amount."
                )

            line_key = tuple(
                values[column]
                for column in config["columns"]
            )

            duplicate_of_row = seen_lines.get(line_key)

            if duplicate_of_row is None:
                seen_lines[line_key] = row_number

            grouped[reference].append({
                "journal_id": values[config["journal_id"]],
                "posting_date": values[config["date"]],
                "account_code": values[config["account_code"]],
                "account_name": values[config["account_name"]],
                "currency": (
                    (row.get("currency") or "").strip().upper()
                ),
                "debit": debit,
                "credit": credit,
                "row_number": row_number,
                "duplicate_of_row": duplicate_of_row,
            })

    return grouped


def summarize_transactions(transactions):
    duplicate_lines = [
        {
            "row": row["row_number"],
            "duplicate_of_row": row["duplicate_of_row"],
        }
        for row in transactions
        if row["duplicate_of_row"] is not None
    ]

    account_totals = defaultdict(
        lambda: {
            "debit": ZERO,
            "credit": ZERO,
        }
    )

    for row in transactions:
        account_code = row["account_code"]
        account_totals[account_code]["debit"] += row["debit"]
        account_totals[account_code]["credit"] += row["credit"]

    return {
        "total_debit": sum(
            (row["debit"] for row in transactions),
            ZERO,
        ),
        "total_credit": sum(
            (row["credit"] for row in transactions),
            ZERO,
        ),
        "journal_ids": sorted({
            row["journal_id"]
            for row in transactions
            if row["journal_id"]
        }),
        "posting_dates": sorted({
            row["posting_date"]
            for row in transactions
        }),
        "currencies": sorted({
            row["currency"]
            for row in transactions
        }),
        "duplicate_lines": duplicate_lines,
        "account_totals": dict(account_totals),
    }


def validate_account_mappings(
    source_groups: dict,
    target_groups: dict,
    account_mappings: dict[str, str],
) -> None:
    source_codes = {
        row["account_code"]
        for rows in source_groups.values()
        for row in rows
    }

    target_codes = {
        row["account_code"]
        for rows in target_groups.values()
        for row in rows
    }

    missing = sorted(source_codes - set(account_mappings))

    if missing:
        raise ValueError(
            "Confirmed account mappings are missing for SOURCE account "
            f"codes: {', '.join(missing)}."
        )

    invalid = sorted({
        f"{source_code} -> {target_code}"
        for source_code, target_code in account_mappings.items()
        if source_code in source_codes and target_code not in target_codes
    })

    if invalid:
        raise ValueError(
            "Account mappings reference TARGET account codes that do not "
            f"exist in the TARGET file: {', '.join(invalid)}."
        )


def compare_account_totals(
    source,
    target,
    account_mappings: dict[str, str],
) -> list[dict]:
    source_by_target = defaultdict(
        lambda: {
            "debit": ZERO,
            "credit": ZERO,
            "source_codes": [],
        }
    )

    for source_code, totals in source["account_totals"].items():
        target_code = account_mappings[source_code]

        source_by_target[target_code]["debit"] += totals["debit"]
        source_by_target[target_code]["credit"] += totals["credit"]
        source_by_target[target_code]["source_codes"].append(source_code)

    all_target_codes = sorted(
        set(source_by_target) | set(target["account_totals"])
    )

    comparisons = []

    for target_code in all_target_codes:
        source_totals = source_by_target.get(
            target_code,
            {
                "debit": ZERO,
                "credit": ZERO,
                "source_codes": [],
            },
        )

        target_totals = target["account_totals"].get(
            target_code,
            {
                "debit": ZERO,
                "credit": ZERO,
            },
        )

        debit_difference = (
            source_totals["debit"] - target_totals["debit"]
        )
        credit_difference = (
            source_totals["credit"] - target_totals["credit"]
        )

        matches = (
            debit_difference == ZERO
            and credit_difference == ZERO
        )

        comparisons.append({
            "target_account_code": target_code,
            "source_account_codes": sorted(
                source_totals["source_codes"]
            ),
            "source_total_debit": str(source_totals["debit"]),
            "source_total_credit": str(source_totals["credit"]),
            "target_total_debit": str(target_totals["debit"]),
            "target_total_credit": str(target_totals["credit"]),
            "debit_difference": str(debit_difference),
            "credit_difference": str(credit_difference),
            "status": "PASS" if matches else "FAIL",
        })

    return comparisons


def reconcile_csv_files(
    source_path: str | Path,
    target_path: str | Path,
    account_mappings: dict[str, str] | None = None,
) -> list[dict]:

    source_groups = read_grouped_transactions(
        source_path,
        "SOURCE",
    )

    target_groups = read_grouped_transactions(
        target_path,
        "TARGET",
    )

    if account_mappings is not None:
        validate_account_mappings(
            source_groups,
            target_groups,
            account_mappings,
        )

    all_references = sorted(
        set(source_groups) | set(target_groups)
    )

    results = []

    for reference in all_references:
        source_rows = source_groups.get(reference)
        target_rows = target_groups.get(reference)

        source = (
            summarize_transactions(source_rows)
            if source_rows else None
        )

        target = (
            summarize_transactions(target_rows)
            if target_rows else None
        )

        source_debit = source["total_debit"] if source else None
        source_credit = source["total_credit"] if source else None
        target_debit = target["total_debit"] if target else None
        target_credit = target["total_credit"] if target else None

        debit_difference = (
            source_debit - target_debit
            if source and target else None
        )

        credit_difference = (
            source_credit - target_credit
            if source and target else None
        )

        account_comparisons = []

        if source and target and account_mappings is not None:
            account_comparisons = compare_account_totals(
                source,
                target,
                account_mappings,
            )

        if source is None:
            result_status = "MISSING_IN_SOURCE"

        elif target is None:
            result_status = "MISSING_IN_TARGET"

        elif debit_difference != ZERO or credit_difference != ZERO:
            result_status = "FAIL"

        elif any(
            item["status"] == "FAIL"
            for item in account_comparisons
        ):
            result_status = "FAIL"

        elif source["duplicate_lines"] or target["duplicate_lines"]:
            result_status = "NEEDS_REVIEW"

        else:
            source_context_valid = (
                len(source["posting_dates"]) == 1
                and len(source["currencies"]) == 1
            )

            target_context_valid = (
                len(target["posting_dates"]) == 1
                and len(target["currencies"]) == 1
            )

            context_matches = (
                source["posting_dates"] == target["posting_dates"]
                and source["currencies"] == target["currencies"]
            )

            if (
                source_context_valid
                and target_context_valid
                and context_matches
            ):
                result_status = "PASS"
            else:
                result_status = "NEEDS_REVIEW"

        journal_ids = (
            source["journal_ids"]
            if source and source["journal_ids"]
            else target["journal_ids"]
            if target else []
        )

        journal_entry_id = (
            journal_ids[0] if journal_ids else reference
        )

        currency_code = None

        if source and len(source["currencies"]) == 1:
            currency_code = source["currencies"][0]

        elif target and len(target["currencies"]) == 1:
            currency_code = target["currencies"][0]

        if (
            source
            and target
            and source["currencies"] != target["currencies"]
        ):
            currency_code = None

        details = {
            "source_journal_ids": (
                source["journal_ids"] if source else []
            ),
            "target_journal_ids": (
                target["journal_ids"] if target else []
            ),
            "source_posting_dates": (
                source["posting_dates"] if source else []
            ),
            "target_posting_dates": (
                target["posting_dates"] if target else []
            ),
            "source_currencies": (
                source["currencies"] if source else []
            ),
            "target_currencies": (
                target["currencies"] if target else []
            ),
            "source_duplicate_lines": (
                source["duplicate_lines"] if source else []
            ),
            "target_duplicate_lines": (
                target["duplicate_lines"] if target else []
            ),
        }

        if account_mappings is not None:
            details["account_comparisons"] = account_comparisons

        results.append({
            "journal_entry_id": journal_entry_id,
            "document_reference": reference,
            "source_total_debit": source_debit,
            "source_total_credit": source_credit,
            "target_total_debit": target_debit,
            "target_total_credit": target_credit,
            "debit_difference": debit_difference,
            "credit_difference": credit_difference,
            "currency_code": currency_code,
            "status": result_status,
            "details": details,
        })

    return results
