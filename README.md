# rest_data_collector

A small Dockerized REST API that appends submitted text data to files in `/app/output_folder`.
The Docker Compose stack bind mounts that path to `./output_folder` on the host.

## Configuration

Create a `.env` file next to `docker-compose.yml` with a generated API key:

```bash
printf 'API_KEY=%s\n' "$(openssl rand -hex 32)" > .env
```

The generated key is used as the `X-API-Key` header value for protected API requests.

## Run with the published GHCR image

`docker-compose.yml` runs the image published to GitHub Container Registry (GHCR). Set the image name to your repository's package before starting the service:

```bash
export REST_DATA_COLLECTOR_IMAGE=ghcr.io/<github-owner>/<repository-name>:latest
docker compose up -d
```


The API listens on `http://localhost:8000`.

## Build and run locally

Use `docker-compose.build.yml` as an override when you want to build the Docker image locally instead of pulling from GHCR:

```bash
docker compose -f docker-compose.yml -f docker-compose.build.yml up --build
```

## CI/CD

The GitHub Actions workflow in `.github/workflows/docker-publish.yml` builds the Docker image on pull requests and publishes it to GHCR on pushes to `main`, semantic version tags such as `v1.2.3`, and manual workflow dispatches.

Published images use the repository package path:

```text
ghcr.io/<github-owner>/<repository-name>
```

## Endpoints

### `GET /health`

Returns a simple health check response.

### `POST /append`

Requires an API key in the `X-API-Key` request header.

Request body:

```json
{
  "filename": "example.txt",
  "writable_data": "Text to append\n"
}
```

Example request:

```bash
API_KEY=$(sed -n 's/^API_KEY=//p' .env)

curl -X POST http://localhost:8000/append \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{"filename":"example.txt","writable_data":"hello world\n"}'
```

The service creates or appends to `./output_folder/example.txt` on the host.

Schema and safety rules enforced by the API:

- Request bodies may contain only `filename` and `writable_data`; unknown fields are rejected.
- `filename` must be 1-128 characters, start with an ASCII letter or number, and contain only ASCII letters, numbers, dots, underscores, and hyphens. Path separators, traversal segments, hidden-file style leading dots, spaces, and other characters are rejected.
- `writable_data` must be non-empty UTF-8 text and no more than 1,000,000 characters per request.
- API keys are compared using constant-time comparison.
- The append path refuses directory targets and, where the operating system supports it, symbolic-link targets.
