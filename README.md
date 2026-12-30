<p align="center">
  <img src="artwork/logo.svg" alt="iMuS logo" width="140">
</p>

<h1 align="center">iMuS</h1>

<p align="center">
  A Linux system for learning cybersecurity that you can also use every day.<br>
  Based on Debian 13, with the lightweight XFCE desktop.
</p>

![The iMuS desktop](docs/images/desktop.png)

> [!WARNING]
> **iMuS 0.1 is an early version.** Running it from a USB stick is fine: your disk is not touched.
> **Do not install it on a computer you care about yet.** The installer opens, but a full installation has not been tested.

## What is iMuS?

iMuS is a complete operating system, like Windows or Linux Mint. You put it on a USB stick, start your computer from that stick, and get a ready-to-use desktop.

Security systems such as Kali Linux are made for professionals and are not meant to be your everyday system. iMuS tries to do both jobs:

- **Everyday use:** Firefox with an ad blocker, LibreOffice, Thunderbird, VLC and GIMP.
- **Learning security:** 61 tools, sorted by topic in the menu. Each one has a short description, and terminal tools open with an example command.
- **Laptops:** drivers for common Wi-Fi, sound and graphics hardware are included.

The system starts in French. The installer lets you pick another language, but the iMuS tool descriptions are only in French for now.

## Screenshots

| Security tools, sorted by topic | Terminal and tool card |
| --- | --- |
| ![Menu](docs/images/menu.png) | ![Terminal](docs/images/terminal.png) |
| **Firefox with uBlock Origin** | **Boot menu** |
| ![Firefox](docs/images/firefox.png) | ![Boot menu](docs/images/boot-menu.png) |

## Try it from a USB stick

You need a 64-bit PC (Intel or AMD), 4 GB of RAM or more, and a USB stick of 8 GB or more. **Everything on the stick will be erased.**

### 1. Download the ISO

The ISO is the file that contains the whole system (about 2.7 GB).

1. Sign in to GitHub. Downloads do not work without an account.
2. Open the [successful ISO builds](https://github.com/SuMi-iMuS/imus/actions/workflows/iso.yml?query=is%3Asuccess) and click the first one.
3. Scroll down to **Artifacts** and click `iMuS-0.1-amd64.iso`.

GitHub deletes each ISO after 30 days. If the list has none left, you can [build your own](#build-it-yourself).

### 2. Write it to the USB stick

On Windows, use [Rufus](https://rufus.ie):

1. Select your USB stick, then the ISO.
2. Leave the persistent partition size at 0.
3. Click **Start** and choose **DD Image** mode when asked.
4. If Windows then offers to format the stick, click **Cancel**. Windows simply cannot read it.

### 3. Start the computer from the stick

1. Turn the computer off, plug the stick in, and turn it on while tapping the boot menu key. It is often F12, F9, F11 or Esc, depending on the brand.
2. Choose the USB stick.
3. Choose the first line, **Essayer ou installer iMuS** ("Try or install iMuS").

If the screen stays black, restart and choose the second line, which uses a safer display mode.

| Trial session | |
| --- | --- |
| User | `imus` |
| Password | `live` |

Everything you do in the trial session is lost when you turn the computer off. To go back to your usual system, shut down and remove the stick.

## Security tools

| Topic | Examples |
| --- | --- |
| Network discovery | Nmap, Masscan, Netdiscover |
| Web applications | sqlmap, Nikto, ffuf |
| Passwords | John the Ripper, Hashcat, Hydra |
| Wi-Fi | Aircrack-ng, Wifite, Reaver |
| Traffic analysis | Wireshark, tcpdump, bettercap |
| Files and recovery | Binwalk, TestDisk, ExifTool |
| Defense and privacy | KeePassXC, Lynis, Tor |

Metasploit, Burp Suite and Ghidra are not included because Debian does not package them. You can install them from their official websites.

> [!IMPORTANT]
> Only use these tools on devices you own, or with written permission. Anything else is illegal in most countries.

## How iMuS is protected

- The firewall is on, and no service listens to the network.
- Once installed, iMuS is set up to download Debian security fixes automatically every day.
- The ISO contains no ready-made account, password or private key for the installed system.
- It starts with Secure Boot turned on.
- Kernel settings are stricter than Debian's defaults, and AppArmor is active.

Network printer discovery is off for the same reason. To turn it on: `sudo systemctl enable --now avahi-daemon`

If you install iMuS one day, turn on disk encryption in the installer. Without it, anyone who takes the computer can read your files.

## What is tested

After each build, GitHub starts the ISO in a virtual machine, once as a recent PC (UEFI with Secure Boot) and once as an older PC (BIOS). It checks the desktop, the tools and the security settings, and takes screenshots.

**Not tested yet:** a full installation on a disk, and real hardware such as Wi-Fi cards, sound and touchpads.

If something does not work, please [open an issue](https://github.com/SuMi-iMuS/imus/issues) with your computer model and a photo of the screen.

## Build it yourself

You do not need Linux: GitHub does the work for free on public repositories.

1. Click **Fork** at the top of this page.
2. In your copy, open the **Actions** tab and enable workflows.
3. Choose **ISO iMuS**, then **Run workflow**.
4. Wait about 20 minutes. The ISO appears under **Artifacts**.

To build on your own Debian 13 machine instead, with about 25 GB of free space:

```bash
sudo ./construire.sh
```

The ISO is written to the `sortie` folder.

## Customize it

File names and comments in this project are in French. This is where to look:

| To change | Edit |
| --- | --- |
| Installed software | `config/package-lists/` |
| The security tools menu | `config/includes.chroot_after_packages/usr/share/imus/outils.txt` |
| Logo and wallpaper | `artwork/` |
| Desktop theme and taskbar | `config/includes.chroot_after_packages/etc/skel/.config/xfce4/` |
| USB boot menu | `config/bootloaders/grub-pc/` |
| Installer | `config/includes.chroot_after_packages/etc/calamares/` |
| Version number | `imus.conf` |

## Credits

iMuS is built with [Debian](https://www.debian.org), [live-build](https://wiki.debian.org/DebianLive), [XFCE](https://www.xfce.org) and [Calamares](https://calamares.io). It is an independent project, not affiliated with or endorsed by Debian.
