# Pharmagent

Buildr Pharma System provides an end-to-end automated analysis workflow inspired by Maisa KPU, combining reasoning, execution, and full auditability across pharmaceutical document reviews.

## Key Components
- **Reasoning Engine**: Plans analyses, reasons about execution steps, and evaluates results.
- **Execution Engine**: Runs concrete actions including PDF extraction, compliance checks, and data extraction tools.
- **Chain of Work**: Maintains a detailed audit trail for every decision and action.
- **Orchestrator**: Coordinates reasoning and execution engines while updating database state.
- **FastAPI Backend**: Exposes API endpoints for creating, retrieving, and auditing analyses.
- **Next.js Frontend**: Allows file uploads, monitors analysis progress, and visualizes audit trails.

## Running Locally
1. Start dependencies and services:
   ```bash
   docker-compose up --build
   ```
2. Access the backend at `http://localhost:8000` and the frontend at `http://localhost:3000`.

For development without Docker, refer to the comments within the backend and frontend directories for required environment variables and scripts.
