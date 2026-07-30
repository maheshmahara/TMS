# EWMS Workflow Discovery Portal

A Docker-ready web application for collecting organization workflow information, maintaining response records, and automatically generating organization charts and workflow diagrams.

## Included
- Responsive staff workflow questionnaire
- SQLite database persisted through Docker volume
- Admin response dashboard and search
- Response charts by branch and department
- Individual response view and deletion
- CSV export
- Automatic organization chart from `Full Name` + `Reports To`
- Automatic current-workflow diagrams from assignment, reporting and approval answers
- Dockerfile and Docker Compose

## Start with Docker
1. Install Docker Desktop.
2. Open Terminal in this project folder.
3. Run:

```bash
docker compose up --build
```

4. Open:
- Staff form: http://localhost:8000
- Admin records: http://localhost:8000/admin
- Organization chart: http://localhost:8000/organization-chart
- Workflow diagrams: http://localhost:8000/workflow-diagram

## Stop
```bash
docker compose down
```

Data remains in the named Docker volume `ewms_data`.

## Reset all data
```bash
docker compose down -v
```

## Important prototype note
The admin pages do not yet include login authentication. Add authentication before publishing on a public server. For internal demonstration on a trusted local network, this version is suitable.

## Recommended next production upgrades
- Admin login and role-based access
- Configurable branches, departments and positions
- PostgreSQL instead of SQLite
- Excel import/export
- Employee master and exact supervisor selector
- Diagram editing and approval
- Nepali/English language toggle
- HTTPS, backups and audit logs
