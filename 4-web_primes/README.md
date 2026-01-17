# Browser-Based Distributed Computing MVP

A web-based distributed computing system that allows browsers to contribute computational power by running Python code via Pyodide/WebAssembly.

## How It Works

1. **Server** (Python Flask) manages task distribution and result collection
2. **Browser Workers** download Pyodide runtime and execute Python workload directly in the browser
3. **Task Queue** distributes work across all connected browsers
4. **Real-time Stats** track progress and active workers

## Architecture

```
┌─────────────────┐
│  Flask Server   │ ← Manages task/result queues
│   (port 5554)   │ ← Serves web interface
└────────┬────────┘
         │
    ┌────┴────┐
    │   HTTP  │
    └────┬────┘
         │
┌────────▼─────────────────────────────────┐
│  Browser 1    Browser 2    Browser 3    │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  │
│  │ Pyodide │  │ Pyodide │  │ Pyodide │  │
│  │ (Python)│  │ (Python)│  │ (Python)│  │
│  └─────────┘  └─────────┘  └─────────┘  │
└──────────────────────────────────────────┘
```

## Setup Instructions

### 1. Install Dependencies

From the `browser` directory:

```bash
pip install -r requirements.txt
```

Or if you have a virtual environment (recommended):

```bash
# Activate your virtual environment first
source ../env/bin/activate  # On Linux/Mac
# or
..\env\Scripts\activate  # On Windows

pip install -r requirements.txt
```

### 2. Start the Server

```bash
python server.py
```

The server will start on `http://0.0.0.0:5554`

### 3. Access from Browsers

**On the same machine:**
- Open `http://localhost:5554`

**From other machines on the network:**
- Find your server's IP address:
  ```bash
  # Linux/Mac
  ip addr show
  # or
  ifconfig

  # Windows
  ipconfig
  ```
- Open `http://<SERVER_IP>:5554` in any browser

### 4. Start Contributing

1. Click **"Start Contributing"** button
2. Wait for Pyodide to load (~10-15MB, one-time download)
3. Browser will start processing tasks automatically
4. Watch real-time statistics update

## Features

- **Zero Installation for Workers**: Just open a browser
- **Pure Python Workload**: No JavaScript porting needed
- **Real-time Statistics**: Track progress across all workers
- **Automatic Task Distribution**: Fair work distribution
- **Network-Accessible**: Share via IP on local network

## Customizing the Workload

The computation logic lives in `/simple/workload.py`. To change what gets computed:

1. Edit `../simple/workload.py` with your desired computation
2. Update task list in `server.py` (line 18):
   ```python
   TASK_LIST = list(range(100000))  # Change this
   ```
3. Restart the server

The browser will automatically fetch and run your new workload!

## API Endpoints

- `GET /` - Main web interface
- `GET /workload.py` - Serves Python workload to browsers
- `GET /api/get_task` - Fetch next task from queue
- `POST /api/submit_result` - Submit completed result
- `POST /api/worker_connect` - Register new worker
- `POST /api/worker_disconnect` - Unregister worker
- `GET /api/stats` - Get current statistics
- `POST /api/save_results` - Save results to file

## File Structure

```
browser/
├── server.py              # Flask server + API
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── static/
    ├── index.html        # Web interface
    ├── worker.js         # Browser worker logic (loads Pyodide)
    └── style.css         # Styling
```

## Performance Notes

- **First Load**: ~10-15MB download for Pyodide runtime (cached afterward)
- **Task Processing**: Similar speed to native Python for CPU-bound tasks
- **Network Overhead**: Minimal - only task numbers and results transmitted
- **Scalability**: Tested with multiple concurrent browsers

## Troubleshooting

**Browser not connecting:**
- Check firewall settings on server machine
- Ensure port 5554 is accessible
- Verify server IP address is correct

**Pyodide fails to load:**
- Check internet connection (CDN required for Pyodide)
- Try different browser (Chrome/Firefox recommended)
- Check browser console for errors

**Tasks not processing:**
- Ensure `../simple/workload.py` exists
- Check browser console for Python errors
- Verify task queue isn't empty

## Future Enhancements

- [ ] WebSocket support for real-time updates
- [ ] Task reassignment for disconnected workers
- [ ] Authentication/password protection
- [ ] Support for complex Python packages (numpy, pandas, etc.)
- [ ] Result visualization dashboard
- [ ] Configurable workload upload via web interface
