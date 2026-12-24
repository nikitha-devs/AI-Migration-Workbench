# AI-Assisted Data Migration & Reconciliation Workbench

## Overview

A Python Full-Stack application designed to help accountants identify data-quality problems and discrepancies when migrating General Ledger (GL) journal entries between accounting systems.

The application is designed to accept source and target CSV files, validate financial records, map accounts and generate reconciliation reports.

## Problem Statement

Financial data migrations can introduce:

- Missing or duplicate journal entries.
- Debit and credit mismatches.
- Incorrect account mappings.
- Invalid dates and amounts.
- Differences between source and target records.

Identifying these problems manually can be time-consuming and error-prone.

## Planned Features

- Upload source and target CSV files.
- Map different CSV column names into a common schema.
- Validate journal entries using deterministic rules.
- Perform document-level and account-level reconciliation.
- Identify missing records, duplicate lines and discrepancies.
- Generate reconciliation reports.
- Provide AI-assisted account mapping suggestions with human review.

## Technology Stack

**Backend:** Python, FastAPI, Pydantic, SQLAlchemy

**Database:** PostgreSQL

**Database Migrations:** Alembic

**Frontend:** React, Vite, JavaScript

**Testing:** pytest

## Project Scope

The initial version supports General Ledger journal entries using synthetic financial data.

Automatic currency conversion, direct ERP integrations and automatic financial corrections are outside the MVP scope.

## Current Project Status

**Current Phase: Backend Development**

### Completed

- FastAPI application setup.
- Health check endpoint.
- PostgreSQL 18.6 database configuration.
- SQLAlchemy database engine and session.
- Six SQLAlchemy database models.
- Alembic database migration setup.
- Six PostgreSQL application tables created.
- Database insert and retrieval test.
- Backend configuration, database and health tests.

**Last recorded test result:** 6 passed.

### In Progress

- Reconciliation run creation API.
- Backend API development.
- CSV upload and validation workflow.

### Planned

- Deterministic financial validation.
- Source and target reconciliation.
- AI-assisted account mapping suggestions.
- React frontend.
- Reconciliation report generation.
- Integration testing and deployment.

## Repository Structure

- `backend/` — FastAPI application, database models, API endpoints and migrations.
- `frontend/` — Planned React frontend.
- `docs/` — Project documentation.
- `sample_data/` — Synthetic CSV test datasets.
- `PROGRESS.md` — Development progress and completed milestones.

## Important Note

This is a portfolio and learning project. It is not intended to replace professional accounting review or production ERP migration controls.