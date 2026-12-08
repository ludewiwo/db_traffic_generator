# Quick Start Guide

## Current Installation Status

✅ **Server dependencies installed** - Express and backend packages ready
✅ **Client dependencies installed** - React and Carbon Design System ready
🔄 **Build in progress** - Creating production build of React application

## Quick Installation Commands

```bash
# Navigate to project directory
cd syslog-config-gui

# Install all dependencies (already done)
npm install
cd client && npm install && cd ..

# Build the client (in progress)
cd client && npm run build && cd ..

# Start the server (next step)
sudo node server/index.js
```

## Access the Application

Once the build completes and server starts:

**URL**: http://localhost:3001

## What to Expect

The application provides 4 main tabs:

1. **Configuration** - Enable UDP/TCP, set ports, configure log paths
2. **Service Control** - Start/stop/restart rsyslog service
3. **Firewall** - Manage firewall rules for syslog ports
4. **Monitoring** - View listening ports and recent logs

## First Time Setup

After accessing the GUI:

1. Go to **Configuration** tab
2. Enable UDP and/or TCP reception
3. Click "Save Configuration"
4. Go to **Service Control** tab
5. Click "Restart Service"
6. Go to **Firewall** tab
7. Enable required ports and click "Apply Firewall Rules"
8. Go to **Monitoring** tab to verify everything is working

## Troubleshooting

### Build taking too long?
The React build process can take 1-3 minutes depending on system resources.

### Permission errors?
Make sure to run the server with sudo:
```bash
sudo node server/index.js
```

### Port 3001 already in use?
Check what's using it:
```bash
sudo ss -tulpn | grep 3001
```

### Can't access from browser?
Check firewall:
```bash
sudo firewall-cmd --list-ports
sudo firewall-cmd --permanent --add-port=3001/tcp
sudo firewall-cmd --reload
```

## Development Mode (Alternative)

If you prefer to run in development mode with hot reload:

```bash
# Terminal 1 - Start server
cd syslog-config-gui
sudo npm run server

# Terminal 2 - Start client
cd syslog-config-gui/client
npm start
```

This will:
- Server runs on port 3001
- Client runs on port 3000 with hot reload
- Client proxies API requests to server

## Next Steps

1. Wait for build to complete
2. Start the server with `sudo node server/index.js`
3. Open browser to http://localhost:3001
4. Configure rsyslog through the GUI
5. Test remote logging from client machines

## Support

- Full documentation: [README.md](README.md)
- Installation guide: [INSTALLATION.md](INSTALLATION.md)
- Manual setup: [../docs/redhat9-remote-syslog-setup.md](../docs/redhat9-remote-syslog-setup.md)