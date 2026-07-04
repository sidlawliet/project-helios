# API Reference

Base URL: `/api/v1`

## Health

```
GET /health
```
Returns: `{"status": "ok", "version": "0.1.0"}`

## Repositories

### Create Repository
```
POST /api/v1/repositories
Body: {"url": "https://github.com/owner/repo", "branch": "main"}
Returns 202: {"id": "uuid", "name": "repo", "status": "pending", ...}
```
Starts clone + indexing in background.

### List Repositories
```
GET /api/v1/repositories?page=1&per_page=20
```

### Get Repository
```
GET /api/v1/repositories/{id}
```

### Delete Repository
```
DELETE /api/v1/repositories/{id}
```
Returns 204.

## Analyses

### Trigger Analysis
```
POST /api/v1/analyses
Body: {"repository_id": "uuid"}
Returns 202: {"id": "uuid", "status": "queued", ...}
```
Runs all 4 agents in parallel.

### Get Analysis
```
GET /api/v1/analyses/{id}
```
Returns status, progress, result_summary with finding counts.

### Get Agents
```
GET /api/v1/analyses/{id}/agents
```
Returns per-agent status, progress, findings count.

### Get Findings
```
GET /api/v1/analyses/{id}/findings
```
Returns all findings across all agents.

## Reports

### List Reports
```
GET /api/v1/analyses/{id}/reports
```

### Get Report
```
GET /api/v1/analyses/{id}/reports/{type}
```
Types: architecture, code_review, security, performance.

### Export Report
```
GET /api/v1/analyses/{id}/reports/{type}/export
```
Returns Markdown file download.

## Files

### Get File Tree
```
GET /api/v1/repositories/{repo_id}/files
```
Returns recursive tree structure.

### Get File Detail
```
GET /api/v1/repositories/{repo_id}/files/{path}
```
Returns file metadata, AI summary, dependencies.
