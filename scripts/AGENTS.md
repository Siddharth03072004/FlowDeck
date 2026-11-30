# Server Scripts

- `start.sh` and `stop.sh` are the macOS/Linux Docker scripts.
- `start.ps1` and `stop.ps1` are the Windows PowerShell Docker scripts.
- The start scripts build the root Dockerfile, load environment variables from the root `.env`, and run the app on port 8000 by default. They report an existing running app, and remove/recreate a stopped container before rebuilding.
- Set `CONTAINER_NAME`, `IMAGE_NAME`, and `PORT` to override the defaults.
- The stop scripts stop the named application container; the next start removes and recreates it.
