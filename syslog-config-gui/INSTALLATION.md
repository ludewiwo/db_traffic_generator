# Installation Guide - Rsyslog Configuration Manager

Complete step-by-step installation guide for the Rsyslog Configuration Manager on Red Hat Enterprise Linux 9.

## Prerequisites Check

Before installation, verify your system meets these requirements:

```bash
# Check RHEL version
cat /etc/redhat-release
# Should show: Red Hat Enterprise Linux release 9.x

# Check Node.js version (should be 16.x or higher)
node --version

# Check npm version (should be 8.x or higher)
npm --version

# Check if rsyslog is installed
rpm -q rsyslog

# Verify you have sudo access
sudo -v
```

## Step 1: Install Node.js (if not installed)

If Node.js is not installed or version is too old:

```bash
# Enable Node.js 18 module
sudo dnf module enable nodejs:18

# Install Node.js and npm
sudo dnf install nodejs npm -y

# Verify installation
node --version
npm --version
```

## Step 2: Install rsyslog (if not installed)

```bash
# Install rsyslog
sudo dnf install rsyslog -y

# Enable and start rsyslog
sudo systemctl enable rsyslog
sudo systemctl start rsyslog

# Verify rsyslog is running
sudo systemctl status rsyslog
```

## Step 3: Download the Application

Choose one of these methods:

### Option A: Using Git

```bash
# Install git if needed
sudo dnf install git -y

# Clone the repository
cd /opt
sudo git clone <repository-url> syslog-config-gui
cd syslog-config-gui
```

### Option B: Manual Download

```bash
# Create directory
sudo mkdir -p /opt/syslog-config-gui
cd /opt/syslog-config-gui

# Download and extract files
# (Upload your files here or use scp/rsync)
```

## Step 4: Install Dependencies

```bash
cd /opt/syslog-config-gui

# Install all dependencies (server and client)
npm run install-all

# Or install separately:
# npm install                    # Server dependencies
# cd client && npm install       # Client dependencies
```

This will install:
- Express and server dependencies
- React and Carbon Design System
- All required npm packages

## Step 5: Build the Client Application

```bash
cd /opt/syslog-config-gui

# Build the React client for production
npm run build
```

This creates an optimized production build in `client/build/`.

## Step 6: Configure Firewall for Web Interface

```bash
# Open port 3001 for the web interface
sudo firewall-cmd --permanent --add-port=3001/tcp

# Reload firewall
sudo firewall-cmd --reload

# Verify the rule
sudo firewall-cmd --list-ports
```

## Step 7: Create Systemd Service (Optional but Recommended)

Create a systemd service for automatic startup:

```bash
# Create service file
sudo tee /etc/systemd/system/syslog-config-gui.service > /dev/null <<EOF
[Unit]
Description=Rsyslog Configuration Manager
After=network.target rsyslog.service

[Service]
Type=simple
User=root
WorkingDirectory=/opt/syslog-config-gui
ExecStart=/usr/bin/node /opt/syslog-config-gui/server/index.js
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
sudo systemctl daemon-reload

# Enable the service
sudo systemctl enable syslog-config-gui

# Start the service
sudo systemctl start syslog-config-gui

# Check status
sudo systemctl status syslog-config-gui
```

## Step 8: Verify Installation

```bash
# Check if the service is running
sudo systemctl status syslog-config-gui

# Check if the port is listening
sudo ss -tulpn | grep 3001

# View logs
sudo journalctl -u syslog-config-gui -f
```

## Step 9: Access the Application

Open a web browser and navigate to:

```
http://<server-ip>:3001
```

For example:
- Local access: http://localhost:3001
- Remote access: http://192.168.1.100:3001

## Step 10: Initial Configuration

1. **Configuration Tab**:
   - Enable UDP and/or TCP reception
   - Set ports (default: 514)
   - Configure remote log path
   - Click "Save Configuration"

2. **Service Control Tab**:
   - Verify rsyslog is running
   - Enable on boot if not already enabled

3. **Firewall Tab**:
   - Open required syslog ports (514/udp and/or 514/tcp)
   - Click "Apply Firewall Rules"

4. **Monitoring Tab**:
   - Verify ports are listening
   - Check recent logs

## Troubleshooting Installation

### Issue: Node.js version too old

```bash
# Remove old Node.js
sudo dnf remove nodejs npm -y

# Install newer version
sudo dnf module enable nodejs:18
sudo dnf install nodejs npm -y
```

### Issue: Permission denied errors

```bash
# Ensure running with sudo
sudo npm start

# Or if using systemd service
sudo systemctl restart syslog-config-gui
```

### Issue: Port 3001 already in use

```bash
# Find what's using the port
sudo ss -tulpn | grep 3001

# Kill the process or change the port in server/index.js
# Edit the PORT variable at the top of the file
```

### Issue: Cannot connect to web interface

```bash
# Check firewall
sudo firewall-cmd --list-ports

# Add port if missing
sudo firewall-cmd --permanent --add-port=3001/tcp
sudo firewall-cmd --reload

# Check if service is running
sudo systemctl status syslog-config-gui

# Check SELinux (if enabled)
sudo ausearch -m avc -ts recent
```

### Issue: Build fails

```bash
# Clear npm cache
npm cache clean --force

# Remove node_modules and reinstall
rm -rf node_modules client/node_modules
npm run install-all

# Try building again
npm run build
```

## Uninstallation

To remove the application:

```bash
# Stop and disable service
sudo systemctl stop syslog-config-gui
sudo systemctl disable syslog-config-gui

# Remove service file
sudo rm /etc/systemd/system/syslog-config-gui.service
sudo systemctl daemon-reload

# Remove application directory
sudo rm -rf /opt/syslog-config-gui

# Close firewall port (optional)
sudo firewall-cmd --permanent --remove-port=3001/tcp
sudo firewall-cmd --reload
```

## Upgrading

To upgrade to a new version:

```bash
# Stop the service
sudo systemctl stop syslog-config-gui

# Backup current installation
sudo cp -r /opt/syslog-config-gui /opt/syslog-config-gui.backup

# Pull new version (if using git)
cd /opt/syslog-config-gui
sudo git pull

# Or replace files manually

# Install dependencies
npm run install-all

# Build client
npm run build

# Restart service
sudo systemctl start syslog-config-gui

# Verify
sudo systemctl status syslog-config-gui
```

## Security Hardening

### 1. Restrict Network Access

```bash
# Allow only specific IP addresses
sudo firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="192.168.1.0/24" port port="3001" protocol="tcp" accept'
sudo firewall-cmd --reload
```

### 2. Use HTTPS with Reverse Proxy

Install nginx as reverse proxy:

```bash
# Install nginx
sudo dnf install nginx -y

# Configure nginx (example)
sudo tee /etc/nginx/conf.d/syslog-gui.conf > /dev/null <<EOF
server {
    listen 443 ssl;
    server_name syslog.example.com;
    
    ssl_certificate /etc/pki/tls/certs/server.crt;
    ssl_certificate_key /etc/pki/tls/private/server.key;
    
    location / {
        proxy_pass http://localhost:3001;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }
}
EOF

# Enable and start nginx
sudo systemctl enable nginx
sudo systemctl start nginx
```

### 3. Add Authentication

Consider adding authentication middleware to the Express server for production use.

## Next Steps

After installation:

1. Review the [README.md](README.md) for usage instructions
2. Check the [Red Hat 9 Remote Syslog Setup Guide](../docs/redhat9-remote-syslog-setup.md)
3. Configure your syslog clients to send logs to this server
4. Monitor the application logs: `sudo journalctl -u syslog-config-gui -f`

## Support

For issues during installation:
- Check the troubleshooting section above
- Review system logs: `sudo journalctl -xe`
- Verify all prerequisites are met
- Ensure proper permissions and sudo access