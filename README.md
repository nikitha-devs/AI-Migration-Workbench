# AI-Assisted Data Migration & Reconciliation Workbench

## Overview

A Python Full-Stack application designed to help accountants identify data-quality problems and discrepancies when migrating General Ledger (GL) journal entries between accounting systems.

The application accepts source and target CSV files, validates financial records, maps accounts and generates reconciliation reports.

## Problem

Financial data migrations can introduce:
- Missing or duplicate journal entries.
- Debit and credit mismatches.
- Incorrect account mappings.
- Invalid dates and amounts.
- Differences between source and target records.

Manual identification of these problems can be time-consuming.

## Planned Features

- Upload source and target CSV files.
- Map different CSV column names into a common schema.
- Validate journal entries using deterministic rules.
- Perform document-level and account-level reconciliation.
- Identify missing records, duplicate lines and discrepancies.
- Generate reconciliation reports.
- Provide AI-assisted mapping suggestions with human review.

## Technology Stack

**Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic

**Database:** PostgreSQL

**Frontend:** React, Vite, JavaScript

**Testing:** pytest

## Project Scope

The initial version supports General Ledger journal entries using synthetic financial data.

Automatic currency conversion, direct ERP integrations and automatic financial corrections are outside the MVP scope.

## Project Status

Currently in the design and setup phase. Implementation has not started.

## Repository Structure

- `backend/` — Backend application
- `frontend/` — React application
- `docs/` — Project documentation
- `sample_data/` — Synthetic CSV test datasets
- `PROGRESS.md` — Development progress

## Important Note

This is a portfolio and learning project. It is not intended to replace professional accounting review or production ERP migration controls.