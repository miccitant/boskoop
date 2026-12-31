# boskoop 22.3 (based on Linux Mint Xfce) for older Intel Macs

[Deutsch](ANLEITUNG.md) · **English**

A ready-made Linux Mint that feels like a Mac on an older Intel Mac (MacBook, iMac, Mac mini, about 2009–2015).

Never used Linux? Then read the [step-by-step guide for Mac users](HOW-TO.md) first.

## What's inside

- Mac look: WhiteSur theme (dark), Dock at the bottom (Plank), top bar with a global app menu
- Mac shortcuts with Cmd (Toshy): Cmd+C/V, Cmd+Tab, Cmd+Q and so on; Option key for special characters
- Trackpad: natural scrolling, tap to click, two-finger right-click, calm scrolling with momentum, gestures; three fingers slide to the next desktop
- Our own apps: Calendar, Slip Box (notes), Showcase (PDFs and pictures), Snap Box (photos with the camera), Couch Cinema (movies, music, photos in full screen), Scrapbook, Button Press (your own pixel icons), Picker (programs from GitHub)
- 43 widgets for the desktop and the Windowsill, two icon sets (Pixels or "Polished")
- Several displays like on a Mac, each with its own menu bar
- Battery charge limit of 80 % on MacBooks (app "Battery Limit" in the Settings menu), spares old batteries
- Fan control for Macs (mbpfan), so it doesn't get too hot
- Energy mode (speedometer icon at the top right): "Quiet" keeps the fan almost silent, "Balanced" gives full power for short bursts and stays calm under sustained load, "Power" gives full performance, for example for games (when a game starts, boskoop switches to Power by itself). More: [Energy and fans](ENERGIE.md#english)
- Wi-Fi driver for Broadcom chips (most Macs up to 2015)
- More performance with little RAM: zram (compressed memory), GameMode for games
- Software Update with one click (Apple menu), automatic if you like
- Firewall switched on; it asks when a program wants to accept connections. Sharing only works on networks you mark as home
- KeePassXC (passwords without a cloud), Prism Launcher (Minecraft Java)
- Migration assistant "Import Data from Mac" (see below)
- In English and German: boskoop's own apps follow the language chosen during installation

Not included: Google Chrome and other software that may not be redistributed. Everyone installs those themselves.

## Writing it to a USB stick (8 GB or more, will be erased)

- Linux (new, please test): [Setzling-Linux.deb](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.deb) (Ubuntu, Mint, Debian) or [.rpm](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.rpm) (Fedora, openSUSE)
- Linux Mint: right-click the ISO file → "Open With USB Image Writer" → choose the stick → Write
- Mac: easiest with [Seedling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip), downloads and checks boskoop itself and writes the stick (macOS 10.9 and newer, see [README](../programme/setzling/LIESMICH.md#english))
- Mac or Windows: with balenaEtcher (etcher.balena.io). On macOS 10.15 (Catalina) its icon is crossed out; use [balenaEtcher 1.19.25](https://github.com/balena-io/etcher/releases/download/v1.19.25/balenaEtcher-1.19.25-x64.dmg) there. On macOS 10.14 and older, use Seedling.

## Installing

1. Plug the stick into the Mac, turn it on and immediately hold down the **Option key (Alt)**.
2. Choose the yellow **"EFI Boot"** icon.
3. In the start menu choose "Start boskoop". Now everything runs from the stick and can be tried out.
4. On the desktop, double-click **"Install boskoop …"**: language, keyboard (just choose your country's layout, for example "English (US)": on a MacBook the Mac variant sets itself up at first start), Wi-Fi, "Erase disk and install …", name and password.
5. Restart, pull out the stick, log in. At the first login the Mac setup briefly configures itself. Afterwards **log out and log in again once**.

Warning: "Erase disk" removes macOS and all data on the Mac. Back up first!

## Installing to an external disk (macOS stays)

boskoop also runs from an external disk (USB, Thunderbolt or FireWire, 20 GB or more). The built-in disk with macOS stays untouched. This is included from boskoop 22.3.4.

1. Start the Mac from the stick (steps 1 to 3 above) and connect the external disk. Unplug other external disks, such as a Time Machine backup.
2. On the desktop, double-click **"Install to External Disk"**, choose the disk and confirm that it will be erased.
3. The usual installer opens. At "Installation type" choose **"Erase disk and install …"**: only the external disk can be seen, the built-in one is hidden until the end.
4. **Starting:** connect the disk, turn the Mac on and hold **⌥** right away, then choose **"EFI Boot"** with the boskoop mark. Without ⌥ the Mac starts macOS as usual.

The disk starts on its own, also on another Intel Mac (2006 to 2017, see the [model list](MODELLE.en.md)). On USB 3 or Thunderbolt this is quick. On USB 2 (most Macs before 2012) it works too, but much slower.

## Which Macs?

| Model | Status | Note |
|---|---|---|
| MacBook, MacBook Pro / Air 2009–2011 | ✓ (Broadcom or Atheros driver) | Light mode is chosen automatically; SSD and 4 GB RAM highly recommended |
| MacBook Pro / Air 2012 | ✓ (Broadcom driver) | Non-Retina screens are scaled normally automatically; tested: 13" MacBook Pro, mid 2012 |
| MacBook Pro / Air 2013–2014 | ✓ (Broadcom driver) | tested: 13" MacBook Pro, late 2013 |
| MacBook Pro 2015 | ✓ (kernel driver brcmfmac) | |
| MacBook Air 2015 | ✓ (Broadcom driver) | |
| MacBook 12" 2015 | ✓ | Keyboard and trackpad through a separate driver, limited |
| iMac 2009–2017 | untested, **testers wanted** | should run (same Wi-Fi and graphics chips as the MacBooks) |
| Mac mini 2009–2014 | untested, **testers wanted** | should run |
| Mac Pro 2009–2013 | untested, **testers wanted** | should run |
| Macs from late 2006–2008 (MacBook, iMac, Mac mini, Mac Pro) | experimental, **testers wanted** (tested: white 13" MacBook, early 2008) | 32-bit EFI on some models, runs in light mode |
| MacBooks from 2016 on (Touch Bar, T1 chip) | – | not recommended: keyboard, trackpad and sound cause problems |
| Macs with a T2 chip (2018 and later) or Apple silicon (M1 and newer) | – | doesn't work |

Every model one by one, marked "tested" or "should work": [model list](MODELLE.en.md).

At first start a **device check** looks at model, year, memory, disk and graphics and picks the matching profile: "Full effects" for Macs from 2012 with an SSD, otherwise "Light mode" (no window effects, quicker). You can switch this in the Welcome tour. On old hard disks, apps are also preloaded.
Macs from late 2006 to 2008 with 32-bit EFI start the ISO from 22.3.2 on through their own boot loader (experimental). Core Duo Macs from early 2006 (32-bit processor) don't work. If an old Mac with NVIDIA graphics only shows black at startup, choose "compatibility mode" in the start menu.

Retina screens automatically get double size, normal screens single size. The Mac keyboard and the battery limit set themselves up depending on the model.
Tip: Before installing, briefly try from the stick whether Wi-Fi, sound and the trackpad work.

## Bringing over data from the old Mac

In the Welcome tour, and any time later: press ⌘ + Space and type "migration", in Fruit Basket, or in System Settings > General ("Import Data from Mac"). Sources:

- **Time Machine backup** on an HFS+ drive (macOS up to 10.15 Catalina). Every saved backup can be chosen; the latest is preselected.
- **A Mac's drive**, HFS+ or APFS: taken out and in a USB enclosure, or the old Mac itself over Thunderbolt/FireWire in Target Disk Mode (hold T while turning it on).
- **A folder or USB stick** the data has already been copied to.

What comes over: Documents, Desktop, the Photos library (Photos and iPhoto, originals sorted by year), Pictures, Music, Movies, Downloads, iCloud Drive files that were stored locally, and everything else from the home folder. Also converted:

- Apple Mail → mailboxes for Thunderbird (Documents › Mail from Mac, with a "READ ME" guide)
- Contacts → Contacts.vcf, Calendars → .ics files (Documents › From Mac)
- Safari and Chrome bookmarks → HTML for importing into Firefox; Firefox from the Mac comes over completely, with passwords

The Mac drive is only read. Files already imported are skipped on a second run.

Limits: Decrypt FileVault drives on the Mac first. Linux can't read Time Machine on APFS (macOS 11 and later) yet; in that case copy the data to a stick on the Mac. Export passwords from Safari/Keychain on the Mac as CSV and import them into Firefox or KeePassXC, then delete the CSV.

## iMac, Mac mini and Mac Pro

On desktop Macs everything works like on a MacBook. Only the laptop parts drop out: the battery limit and the trackpad page of the Welcome tour don't appear (the trackpad page does appear when a Magic Trackpad is connected). Quiet/Power and fan control are tuned for MacBooks. The first testers will show how well they suit desktop Macs.

- **Starting from the stick:** best hold the Option key (⌥) on an Apple keyboard or a wired keyboard. On a Windows keyboard it is the Alt key.
- **iMac with Fusion Drive:** the installer shows the SSD and the hard disk as two separate drives. Install boskoop on the SSD (the smaller one); you can use the hard disk for data afterwards.
- **Mac mini and Mac Pro:** connect screen, keyboard and mouse as usual.

Have you tried boskoop on an iMac, Mac mini or Mac Pro? Please add your model to the [model list](MODELLE.en.md), even if something doesn't work.

## Only for Apple hardware

Battery limit, fan control and trackpad settings are meant for Apple hardware. The system also starts on other computers; these parts then simply do nothing.
