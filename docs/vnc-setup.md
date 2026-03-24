# VNC Setup for Crypto GUI

## Server Side

### Install TurboVNC

```bash
wget https://github.com/TurboVNC/turbovnc/releases/download/3.3/turbovnc_3.3_amd64.deb
sudo dpkg -i turbovnc_3.3_amd64.deb
```

### Start VNC Server

```bash
/opt/TurboVNC/bin/vncserver :2 -depth 24 -geometry 1920x1080
```

No special server-side flags needed. Interframe comparison is triggered by the client's `CompressLevel=5`.

### Kill / Restart

```bash
/opt/TurboVNC/bin/vncserver -kill :2
/opt/TurboVNC/bin/vncserver :2 -depth 24 -geometry 1920x1080
```

## Client Side

### Connect Command

```bash
/opt/TurboVNC/bin/vncviewer \
  Encoding=tight Quality=95 Subsampling=1x \
  CompressLevel=5 CursorShape=1 \
  <server-ip>::5902
```

### Parameter Reference

| Parameter | Value | Why |
|-----------|-------|-----|
| `Encoding=tight` | Tight encoding | Best general-purpose for TurboVNC |
| `Quality=95` | Perceptually lossless JPEG | Crisp text, minimal artifacts |
| `Subsampling=1x` | No chroma subsampling | Prevents color bleeding on colored cells |
| `CompressLevel=5` | Level 0 + interframe | Only transmits changed pixels (key setting) |
| `CursorShape=1` | Client-side cursor | Reduces server redraws on mouse move |

### CompressLevel Explained

TurboVNC levels 5-7 = levels 0-2 **plus interframe comparison**. The server keeps a copy of what it last sent and only re-encodes pixels that actually changed. For a trading GUI where 95% of cells stay the same between updates, this cuts VNC traffic dramatically.

### Set as Default (Shell Alias)

Add to `~/.bashrc` or `~/.zshrc` on the **client machine**:

```bash
alias vnc='/opt/TurboVNC/bin/vncviewer Encoding=tight Quality=95 Subsampling=1x CompressLevel=5 CursorShape=1'
```

Then connect with:

```bash
vnc <server-ip>::5902
```

### Connecting via SSH Tunnel

```bash
# Terminal 1: set up tunnel
ssh -L 5902:localhost:5902 user@<server-ip>

# Terminal 2: connect viewer
vnc localhost::5902
```

## Verify Settings

After connecting, press **F8** to open the TurboVNC menu. Check that:

- Encoding: Tight
- Quality: 95
- Compression Level: 5
- Subsampling: 1X
