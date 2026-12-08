# Rsyslog Configuration Manager for Red Hat 9

A modern web-based GUI application for managing rsyslog server configuration on Red Hat Enterprise Linux 9. Built with Node.js, Express, and IBM Carbon Design System.

## Features

- **Configuration Management**: Enable/disable UDP and TCP syslog reception with custom port configuration
- **Service Control**: Start, stop, restart, enable, and disable the rsyslog service
- **Firewall Management**: Configure firewall rules for syslog ports
- **Real-time Monitoring**: View listening ports, recent logs, and service status
- **Configuration Validation**: Validate rsyslog configuration syntax before applying
- **Modern UI**: Built with IBM Carbon Design System for a professional, accessible interface

## Prerequisites

- Red Hat Enterprise Linux 9
- Node.js 16.x or higher
- npm 8.x or higher
- rsyslog package installed
- Root or sudo access for system operations

## Installation

### 1. Clone or Download the Application

```bash
cd /opt
sudo git clone <repository-url> syslog-config-gui
cd syslog-config-gui
```

### 2. Install Dependencies

```bash
# Install server dependencies
npm install

# Install client dependencies
cd client
npm install
cd ..
```

Or use the convenience script:

```bash
npm run install-all
```

### 3. Build the Client Application

```bash
npm run build
```

## Running the Application

### Development Mode

Run both server and client in development mode with hot reload:

```bash
npm run dev
```

- Server runs on: http://localhost:3001
- Client runs on: http://localhost:3000

### Production Mode

Build the client and run the server:

```bash
npm run build
sudo npm start
```

Access the application at: http://localhost:3001

**Note**: The application requires sudo/root privileges to modify system configuration files and control services.

## Usage

### 1. Configuration Tab

- **Enable/Disable Protocols**: Toggle UDP and/or TCP reception
- **Configure Ports**: Set custom port numbers (default: 514)
- **Remote Log Path**: Specify where remote logs should be stored
- **Validate Configuration**: Check rsyslog configuration syntax
- **Save Configuration**: Apply changes to rsyslog.conf

### 2. Service Control Tab

- **View Service Status**: See if rsyslog is running and enabled on boot
- **Start/Stop Service**: Control the rsyslog service
- **Restart Service**: Restart rsyslog to apply configuration changes
- **Enable/Disable on Boot**: Configure automatic startup

### 3. Firewall Tab

- **View Firewall Status**: Check if syslog ports are open
- **Configure Firewall Rules**: Open or close UDP/TCP ports
- **Manual Commands**: Reference for manual firewall configuration

### 4. Monitoring Tab

- **Listening Ports**: View active rsyslog listening ports
- **Recent Logs**: Display last 50 rsyslog service log entries
- **Testing Instructions**: Commands for testing remote logging
- **Monitoring Commands**: Useful commands for troubleshooting

## Configuration Files

- **Server**: `server/index.js` - Express API server
- **Client**: `client/src/` - React application with Carbon components
- **Rsyslog Config**: `/etc/rsyslog.conf` - System rsyslog configuration
- **Backup**: `/etc/rsyslog.conf.backup` - Automatic backup before changes

## API Endpoints

### Configuration
- `GET /api/config` - Get current rsyslog configuration
- `POST /api/config` - Update rsyslog configuration
- `GET /api/config/validate` - Validate rsyslog configuration

### Service Control
- `GET /api/service/status` - Get rsyslog service status
- `POST /api/service/:action` - Control service (start, stop, restart, enable, disable)

### Firewall
- `GET /api/firewall/status` - Get firewall status
- `POST /api/firewall/configure` - Configure firewall rules

### Monitoring
- `GET /api/ports` - Get listening ports
- `GET /api/logs` - Get recent rsyslog logs

## Security Considerations

1. **Run as Root**: The application requires root privileges to modify system files
2. **Network Access**: Restrict access to the web interface using firewall rules
3. **HTTPS**: Consider using a reverse proxy (nginx/Apache) with SSL/TLS
4. **Authentication**: Add authentication middleware for production use
5. **Audit Logs**: Monitor application usage and configuration changes

## Troubleshooting

### Application won't start
```bash
# Check if port 3001 is available
sudo ss -tulpn | grep 3001

# Check Node.js version
node --version

# Check for errors
sudo npm start
```

### Configuration changes not applied
```bash
# Validate rsyslog configuration
sudo rsyslogd -N1

# Check rsyslog service status
sudo systemctl status rsyslog

# View rsyslog logs
sudo journalctl -u rsyslog -n 50
```

### Firewall rules not working
```bash
# Check firewall status
sudo firewall-cmd --list-all

# Verify SELinux is not blocking
sudo ausearch -m avc -ts recent

# Check if ports are listening
sudo ss -tulpn | grep rsyslog
```

### Permission errors
```bash
# Ensure running with sudo
sudo npm start

# Check file permissions
ls -la /etc/rsyslog.conf

# Check SELinux context
ls -Z /etc/rsyslog.conf
```

## Development

### Project Structure

```
syslog-config-gui/
├── server/
│   └── index.js              # Express API server
├── client/
│   ├── public/
│   │   └── index.html        # HTML template
│   ├── src/
│   │   ├── components/       # React components
│   │   │   ├── Header.js
│   │   │   ├── ConfigurationPanel.js
│   │   │   ├── ServicePanel.js
│   │   │   ├── FirewallPanel.js
│   │   │   └── MonitoringPanel.js
│   │   ├── App.js            # Main application
│   │   ├── App.scss          # Application styles
│   │   ├── index.js          # React entry point
│   │   └── index.scss        # Global styles
│   └── package.json          # Client dependencies
├── package.json              # Server dependencies
└── README.md                 # This file
```

### Adding New Features

1. **Add API Endpoint**: Modify `server/index.js`
2. **Create Component**: Add to `client/src/components/`
3. **Update UI**: Modify `client/src/App.js` to include new component
4. **Test**: Run in development mode with `npm run dev`

### Building for Production

```bash
# Build client
cd client
npm run build

# The build folder will be served by Express
```

## Related Documentation

- [Red Hat 9 Remote Syslog Setup Guide](../docs/redhat9-remote-syslog-setup.md)
- [IBM Carbon Design System](https://carbondesignsystem.com/)
- [Rsyslog Documentation](https://www.rsyslog.com/doc/)

## License

MIT

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review rsyslog logs: `sudo journalctl -u rsyslog -f`
3. Validate configuration: `sudo rsyslogd -N1`
4. Check application logs in the terminal

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## Changelog

### Version 1.0.0
- Initial release
- Configuration management
- Service control
- Firewall management
- Real-time monitoring
- IBM Carbon Design System UI