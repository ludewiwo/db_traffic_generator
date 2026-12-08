# Configure Red Hat 9 Server to Receive Remote Syslog Messages

This guide explains how to configure a Red Hat Enterprise Linux 9 (RHEL 9) server to act as a central syslog server that receives log messages from remote systems.

## Prerequisites

- Red Hat Enterprise Linux 9 server
- Root or sudo access
- rsyslog package installed (installed by default)
- Network connectivity between the syslog server and clients

## Step 1: Install rsyslog (if not already installed)

```bash
sudo dnf install rsyslog -y
```

## Step 2: Configure rsyslog to Accept Remote Messages

Edit the rsyslog configuration file:

```bash
sudo vi /etc/rsyslog.conf
```

### Option A: Enable UDP Reception (Port 514)

Uncomment or add these lines to enable UDP syslog reception:

```conf
# Provides UDP syslog reception
module(load="imudp")
input(type="imudp" port="514")
```

### Option B: Enable TCP Reception (Port 514)

Uncomment or add these lines to enable TCP syslog reception (more reliable):

```conf
# Provides TCP syslog reception
module(load="imtcp")
input(type="imtcp" port="514")
```

### Option C: Enable Both UDP and TCP

For maximum compatibility, enable both:

```conf
# Provides UDP syslog reception
module(load="imudp")
input(type="imudp" port="514")

# Provides TCP syslog reception
module(load="imtcp")
input(type="imtcp" port="514")
```

## Step 3: Configure Remote Log Storage (Optional but Recommended)

Add a template to organize logs by hostname and date:

```bash
sudo vi /etc/rsyslog.conf:wq
```

Add these lines before the `#### RULES ####` section:

```conf
# Template for remote host logs
$template RemoteLogs,"/var/log/remote/%HOSTNAME%/%PROGRAMNAME%.log"
*.* ?RemoteLogs
& stop
```

Or use a more detailed template:

```conf
# Template for remote host logs with date
$template RemoteHostLogs,"/var/log/remote/%HOSTNAME%/%$YEAR%-%$MONTH%-%$DAY%.log"
*.* ?RemoteHostLogs
& stop
```

Create the remote logs directory:

```bash
sudo mkdir -p /var/log/remote
sudo chmod 755 /var/log/remote
```

## Step 4: Configure Firewall

Open the required ports in the firewall:

### For UDP (port 514):

```bash
sudo firewall-cmd --permanent --add-port=514/udp
```

### For TCP (port 514):

```bash
sudo firewall-cmd --permanent --add-port=514/tcp
```

### Reload firewall:

```bash
sudo firewall-cmd --reload
```

### Verify firewall rules:

```bash
sudo firewall-cmd --list-all
```

## Step 5: Configure SELinux (if enabled)

Allow rsyslog to bind to network ports:

```bash
sudo semanage port -a -t syslogd_port_t -p udp 514
sudo semanage port -a -t syslogd_port_t -p tcp 514
```

If `semanage` is not available, install it:

```bash
sudo dnf install policycoreutils-python-utils -y
```

Allow rsyslog to write to remote log directories:

```bash
sudo semanage fcontext -a -t var_log_t "/var/log/remote(/.*)?"
sudo restorecon -Rv /var/log/remote
```

## Step 6: Restart and Enable rsyslog

Restart the rsyslog service:

```bash
sudo systemctl restart rsyslog
```

Enable rsyslog to start on boot:

```bash
sudo systemctl enable rsyslog
```

Check the status:

```bash
sudo systemctl status rsyslog
```

## Step 7: Verify Configuration

### Check if rsyslog is listening on the configured ports:

```bash
sudo ss -tulpn | grep rsyslog
```

You should see output like:

```
udp   UNCONN 0      0            0.0.0.0:514       0.0.0.0:*    users:(("rsyslogd",pid=1234,fd=5))
tcp   LISTEN 0      25           0.0.0.0:514       0.0.0.0:*    users:(("rsyslogd",pid=1234,fd=6))
```

### Test from a remote client:

From a remote Linux system, send a test message:

```bash
logger -n <syslog-server-ip> -P 514 "Test message from remote client"
```

Or configure the remote client's rsyslog to forward logs:

```bash
# On the remote client, edit /etc/rsyslog.conf
sudo vi /etc/rsyslog.conf

# Add this line at the end:
*.* @<syslog-server-ip>:514    # For UDP
# OR
*.* @@<syslog-server-ip>:514   # For TCP (note the double @@)

# Restart rsyslog on the client
sudo systemctl restart rsyslog
```

### Check logs on the server:

```bash
# Check main syslog
sudo tail -f /var/log/messages

# Check remote logs (if configured)
sudo tail -f /var/log/remote/*/*
```

## Step 8: Configure Log Rotation (Recommended)

Create a logrotate configuration for remote logs:

```bash
sudo vi /etc/logrotate.d/remote-logs
```

Add the following content:

```conf
/var/log/remote/*/*.log {
    daily
    rotate 30
    missingok
    notifempty
    compress
    delaycompress
    sharedscripts
    postrotate
        /usr/bin/systemctl reload rsyslog > /dev/null 2>&1 || true
    endscript
}
```

## Troubleshooting

### Check rsyslog configuration syntax:

```bash
sudo rsyslogd -N1
```

### View rsyslog logs:

```bash
sudo journalctl -u rsyslog -f
```

### Check for SELinux denials:

```bash
sudo ausearch -m avc -ts recent
```

### Verify network connectivity:

```bash
# From client to server
telnet <syslog-server-ip> 514
nc -zv <syslog-server-ip> 514
```

### Common Issues:

1. **Firewall blocking**: Ensure ports 514/udp and/or 514/tcp are open
2. **SELinux denials**: Check audit logs and configure SELinux policies
3. **Permission issues**: Ensure /var/log/remote has correct permissions
4. **Network issues**: Verify network connectivity between client and server
5. **Configuration errors**: Use `rsyslogd -N1` to validate syntax

## Security Considerations

1. **Restrict access**: Use firewall rules to allow only trusted sources
2. **Use TLS**: For production, consider using rsyslog with TLS encryption
3. **Authentication**: Implement client authentication for TCP connections
4. **Disk space**: Monitor disk usage for log storage
5. **Log retention**: Implement appropriate log rotation policies

## Advanced Configuration: TLS Encryption (Optional)

For secure log transmission, configure rsyslog with TLS:

```conf
# Load required modules
module(load="imtcp" 
       StreamDriver.Name="gtls"
       StreamDriver.Mode="1"
       StreamDriver.Authmode="x509/name")

# Configure TLS
global(
    DefaultNetstreamDriver="gtls"
    DefaultNetstreamDriverCAFile="/etc/pki/rsyslog/ca.pem"
    DefaultNetstreamDriverCertFile="/etc/pki/rsyslog/server-cert.pem"
    DefaultNetstreamDriverKeyFile="/etc/pki/rsyslog/server-key.pem"
)

# Listen on port 6514 for TLS
input(type="imtcp" port="6514")
```

## Summary

Your Red Hat 9 server is now configured to receive remote syslog messages. Key points:

- rsyslog listens on port 514 (UDP/TCP)
- Firewall allows incoming syslog traffic
- SELinux is configured to permit rsyslog operations
- Remote logs are organized by hostname
- Log rotation is configured to manage disk space

For production environments, consider implementing TLS encryption and authentication for secure log transmission.