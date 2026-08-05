# rest_data_collector

A small Dockerized REST API that appends submitted text data to files in `/app/output_folder`.
The Docker Compose stack bind mounts that path to `./output_folder` on the host.

## Configuration

Create a `.env` file next to `docker-compose.yml`:

```env
API_KEY=replace-with-a-secure-key
```

## Run

```bash
docker compose up --build
```

The API listens on `http://localhost:8000`.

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
curl -X POST http://localhost:8000/append \
  -H "Content-Type: application/json" \
  -H "X-API-Key: replace-with-a-secure-key" \
  -d '{"filename":"example.txt","writable_data":"hello world\n"}'
```

The service creates or appends to `./output_folder/example.txt` on the host.
Filenames must be simple file names without path separators to prevent writing outside the mounted output directory.
