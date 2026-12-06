# boskoop 22.3 (based on Linux Mint Xfce) for older MacBooks

[Deutsch](ANLEITUNG.md) · **English**

A ready-made Linux Mint that feels like a Mac on an older Intel MacBook (about 2009–2015).

Never used Linux? Then read the [step-by-step guide for Mac users](HOW-TO.md) first.

## What's inside

- Mac look: WhiteSur theme (dark), Dock at the bottom (Plank), top bar with a global app menu
- Mac shortcuts with Cmd (Toshy): Cmd+C/V, Cmd+Tab, Cmd+Q and so on; Option key for special characters
- Trackpad: natural scrolling, tap to click, two-finger right-click, slow scrolling, gestures (Touchégg)
- Battery charge limit of 80 % (app "Battery Limit" in the Settings menu), spares old batteries
- Fan control for MacBooks (mbpfan), so it doesn't get too hot
- Quiet / Power (speedometer icon at the top right): "Quiet" keeps the fan almost silent, "Power" gives full performance, for example for games
- Wi-Fi driver for Broadcom chips (most MacBooks up to 2015)
- More performance with little RAM: zram (compressed memory), GameMode for games
- Firewall switched on
- KeePassXC (passwords without a cloud), Prism Launcher (Minecraft Java)
- Migration assistant "Import Data from Mac" (see below)
- In English and German: boskoop's own apps follow the language chosen during installation

Not included: Google Chrome and other software that may not be redistributed. Everyone installs those themselves.

## Writing it to a USB stick (8 GB or more, will be erased)

- Linux Mint: right-click the ISO file → "Open With USB Image Writer" → choose the stick → Write
- Mac or Windows: with balenaEtcher (etcher.balena.io)

## Installing

1. Plug the stick into the MacBook, turn it on and immediately hold down the **Option key (Alt)**.
2. Choose the yellow **"EFI Boot"** icon.
3. In the start menu choose "Start boskoop". Now everything runs from the stick and can be tried out.
4. On the desktop, double-click **"Install Linux Mint"**: language, keyboard (just choose your country's layout, for example "English (US)": on a MacBook the Mac variant sets itself up at first start), Wi-Fi, "Erase disk and install Linux Mint", name and password.
5. Restart, pull out the stick, log in. At the first login the Mac setup briefly configures itself. Afterwards **log out and log in again once**.

Warning: "Erase disk" removes macOS and all data on the MacBook. Back up first!

## Which MacBooks?

| Model | Wi-Fi | Note |
|---|---|---|
| MacBook, MacBook Pro / Air 2009–2011 | ✓ (Broadcom or Atheros driver) | Light mode is chosen automatically; SSD and 4 GB RAM highly recommended |
| MacBook Pro / Air 2012 | ✓ (Broadcom driver) | Non-Retina screens are scaled normally automatically |
| MacBook Pro / Air 2013–2014 | ✓ (Broadcom driver) | |
| MacBook Pro 2015 | ✓ (kernel driver brcmfmac) | |
| MacBook Air 2015 | ✓ (Broadcom driver) | |
| MacBook 12" 2015 | ✓ | Keyboard and trackpad through a separate driver, limited |
| 2016 and later (Touch Bar, T1/T2 chip) | – | not recommended: keyboard, trackpad and sound cause problems |

At first start a **device check** looks at model, year, memory, disk and graphics and picks the matching profile: "Full effects" for MacBooks from 2012 with an SSD, otherwise "Light mode" (no window effects, quicker). You can switch this in the Welcome tour. On old hard disks, apps are also preloaded.
Macs from 2006–2007 (32-bit EFI) don't start the ISO. If an old Mac with NVIDIA graphics only shows black at startup, choose "compatibility mode" in the start menu.

Retina screens automatically get double size, normal screens single size. The Mac keyboard and the battery limit set themselves up depending on the model.
Tip: Before installing, briefly try from the stick whether Wi-Fi, sound and the trackpad work.

## Bringing over data from the old Mac

In the menu under Accessories > "Import Data from Mac" (and in the Welcome tour). Sources:

- **Time Machine backup** on an HFS+ drive (macOS up to 10.15 Catalina). Every saved backup can be chosen; the latest is preselected.
- **A Mac's drive**, HFS+ or APFS: taken out and in a USB enclosure, or the old Mac itself over Thunderbolt/FireWire in Target Disk Mode (hold T while turning it on).
- **A folder or USB stick** the data has already been copied to.

What comes over: Documents, Desktop, the Photos library (Photos and iPhoto, originals sorted by year), Pictures, Music, Movies, Downloads, iCloud Drive files that were stored locally, and everything else from the home folder. Also converted:

- Apple Mail → mailboxes for Thunderbird (Documents › Mail from Mac, with a "READ ME" guide)
- Contacts → Contacts.vcf, Calendars → .ics files (Documents › From Mac)
- Safari and Chrome bookmarks → HTML for importing into Firefox; Firefox from the Mac comes over completely, with passwords

The Mac drive is only read. Files already imported are skipped on a second run.

Limits: Decrypt FileVault drives on the Mac first. Linux can't read Time Machine on APFS (macOS 11 and later) yet; in that case copy the data to a stick on the Mac. Export passwords from Safari/Keychain on the Mac as CSV and import them into Firefox or KeePassXC, then delete the CSV.

## Only for MacBooks

Battery limit, fan control and trackpad settings are meant for Apple hardware. The system also starts on other computers; these parts then simply do nothing.
