# Installing boskoop: step by step for Mac users

[Deutsch](SO-GEHTS.md) · **English**

This guide is for you if you have only ever used a Mac and have never touched Linux. You don't need any prior knowledge, and you don't have to type any commands.

**What is boskoop?** A free operating system for old Intel Macs (MacBook, iMac, Mac mini), in other words a replacement for macOS. It is Linux, but it looks like a Mac and works like one: Dock at the bottom, menu bar at the top, Cmd+C and Cmd+V as usual.

**Time needed:** about an hour, plus the download.

**Language:** boskoop speaks English and German. It uses the language you choose during installation. For any other language, boskoop's own apps are shown in English, while the rest of the system (Linux Mint) is in your language.

## What you need

- Your old Mac (Intel, made roughly 2009 to 2015), a MacBook plugged in. iMac and Mac mini work too but are not tested yet: we'd love to hear how it goes.
- A **USB stick with at least 8 GB**. Everything on it will be erased.
- A computer with internet for the download. This can be the old Mac itself, as long as it still starts.
- For MacBooks from 2015 with USB-C only: an adapter for the stick
- For an iMac, Mac mini or Mac Pro: a keyboard with an Option key (⌥), ideally an Apple keyboard or a wired one
- Your Wi-Fi password, for Wi-Fi during setup

Not sure which Mac you have? On the Mac, click the Apple menu at the top left and choose "About This Mac". It says something like "MacBook Pro (13-inch, Late 2013)".

## Step 1: Back up your data

**Important:** Installing erases macOS and all data on the Mac. So back up everything you want to keep first.

- The easiest way is **Time Machine** to an external drive (System Preferences › Time Machine).
- Or copy photos, documents and music by hand to an external drive or a second stick.
- Passwords from Safari: Safari › Preferences › Passwords › Export. Keep the file safe and delete it later.

Later, the built-in migration assistant brings your data back from the backup.

## Step 2: Download boskoop

> 🌱 **Easier on a Mac: [Seedling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (145 KB). Our own small Mac app downloads boskoop, checks it and makes the stick, all in one: download it, open it, click "Start", choose the stick, enter your password. macOS 10.9 and newer, no Terminal, no balenaEtcher. **With it you skip steps 2 and 3 and continue with [step 4](#step-4-start-the-mac-from-the-stick).** Tested so far on macOS 13 Ventura. Please [tell us](https://github.com/miccitant/boskoop/issues/new/choose) whether it works on your Mac; if not, attach the log `~/Library/Logs/Setzling.log`.
>
> **New, for Linux too** (please test): [Setzling-Linux.deb](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.deb) for Ubuntu, Linux Mint and Debian, [Setzling-Linux.rpm](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.rpm) for Fedora and openSUSE. Double-click, install, open "Seedling" from the app menu.

Without Seedling it works like this:

1. Click this link: **[download boskoop-22.3.5.iso](https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso)**. The download starts right away.
2. The file is called `boskoop-22.3.5.iso` and is about 4 GB. With fast internet this takes a few minutes, otherwise half an hour or longer.
3. **Doesn't work?** The same file is also on [SourceForge](https://sourceforge.net/projects/boskoop/files/latest/download).

4. **Check that the download is intact** (recommended, takes a minute): open Terminal (Applications › Utilities › Terminal), paste this line and press Return:

   ```
   shasum -a 256 ~/Downloads/boskoop-22.3.5.iso
   ```

   Mind the space between `256` and `~/Downloads`. The result must be exactly this string:

   `6960fdc4155808b2d0a0af2e861385da687e737caca5c93b6e304931f1b138a9`

   If it shows something else, delete the file and download it again.

An "ISO" is a kind of package that holds the whole system. Don't open it with a double-click; it goes onto the stick in the next step.

## Step 3: Prepare the USB stick

On a Mac, easiest with **[Seedling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (see step 2). Otherwise there is a free app for this called **balenaEtcher**.

1. Download balenaEtcher for your computer from **[etcher.balena.io](https://etcher.balena.io)** and open it. On a Mac: open the file and drag the app into the "Applications" folder.
   - **Mac with macOS 10.15 Catalina?** The latest version needs macOS 11 or newer, so its icon is crossed out. Use **[balenaEtcher 1.19.25](https://github.com/balena-io/etcher/releases/download/v1.19.25/balenaEtcher-1.19.25-x64.dmg)** instead, it does exactly the same.
   - **Mac with macOS 10.14 Mojave or older?** No usable balenaEtcher runs there any more. Use **[Seedling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (see step 2) or make the stick on another computer.

2. Plug in the USB stick.
3. In balenaEtcher:
   - Click **"Flash from file"** and choose `boskoop-22.3.5.iso` from the "Downloads" folder.
   - Click **"Select target"** and choose your USB stick. Make sure it really is the stick and not an external drive.
   - Click **"Flash!"** and enter your password when the Mac asks for it.
4. Wait until "Flash Complete" appears (about 10 minutes). Afterwards the Mac may say it can't read the stick. That's normal, just click "Eject".

## Step 4: Start the Mac from the stick

1. Turn off the Mac and plug in the stick.
2. Turn it on and **immediately hold down the Option key (⌥, also "alt")** until icons appear.
3. Click the yellow **"EFI Boot"** icon (or choose it with the arrow keys and press Enter).
4. A menu with white text appears. Choose **"Start boskoop … - English"** (the second entry; the first starts in German) and press Enter. After a minute or two you see the boskoop desktop.

Now boskoop runs from the stick only. Nothing on the Mac has changed yet. Take your time to check that Wi-Fi, sound and the trackpad work. If you change your mind: turn it off, pull out the stick, and your Mac starts as before.

The screen stays black? Start again and choose "compatibility mode" in the white menu.

## Step 5: Install boskoop

1. On the desktop, double-click **"Install boskoop 22.3.5"**.
2. Choose your language, for example **English**, then "Continue". boskoop's own apps will use this language too.
3. Keyboard: just choose your country's layout, for example "English (US)" or "English (UK)". The Mac keyboard variant sets itself up later.
4. Connect to Wi-Fi when asked.
5. Tick **"Install multimedia codecs"**. This makes videos and music work later.
6. When asked for the installation type, choose **"Erase disk and install …"** and confirm. From here on, macOS is erased.
7. Choose your location (click on the map).
8. Enter your name, a name for the computer and a **password**. Remember the password well, you need it to log in and when you change something in the system.
9. Wait until the installation is finished (about 15 to 30 minutes). Then click **"Restart Now"** and pull out the stick when asked.

## Step 6: The first start

1. Log in with your password.
2. boskoop briefly sets itself up: Mac keyboard, screen size and on a MacBook battery protection, to match your Mac.
3. If asked, **log out and log in again once**.
4. The **Welcome tour** opens. It shows you the most important things and offers to bring over your data from the Mac.

## Getting your data back

In the Welcome tour, and any time later: press ⌘ + Space and type **"migration"** (or use Fruit Basket or System Settings > General) › **"Import Data from Mac"**. Connect your Time Machine drive or the drive with your backups and follow the steps. The assistant brings over documents, photos, music, mail, contacts, calendars and bookmarks. Your backup is only read, never changed.

One catch: boskoop can't read Time Machine backups from macOS 11 (Big Sur) or later yet. In that case, copy the data to a drive or stick by hand on a Mac.

## What's where: from Mac to boskoop

| On the Mac | In boskoop |
|---|---|
| Finder | Sniffer (first icon in the Dock) |
| Spotlight (⌘ Space) | Loupe (⌘ Space) |
| Mission Control | Bird's Eye (three fingers up, F3) |
| Launchpad | Fruit Basket (in the Dock); change the view at the top right: categories, name, date … |
| Night Shift | Candlelight (in Control Center) |
| Time Machine | Preserves (backups) |
| AirDrop | Carrier Pigeon (LocalSend), without an app on the iPhone: “Share with iPhone” (QR code) |
| Universal Clipboard | Shared clipboard: Settings › General › Sharing, pair your devices; from the iPhone with a double tap on its back |
| Share in the right-click menu | Right-click files, “Share”: Mail, Carrier Pigeon or iPhone |
| File Sharing, Printer Sharing | Settings › General › Sharing (home network only) |
| Dashboard (until 2019) | Windowsill (⌥ and the Bird's Eye key F3, in the menu or as a hot corner) |
| Desktop widgets | Right-click the desktop, “Edit Widgets …”: 43 widgets in up to four sizes |
| WindowShade (until Mac OS 9) | ⌥-double-click the title bar, or as the plain double-click: Settings › Desktop & Dock |
| Schedule to turn on and off (until 2022) | Settings › Battery › Schedule |
| Empty the Trash after 30 days | Settings › General › Storage, where folders can also tidy themselves up |
| System 1 to Mac OS 9 | Old Orchard (in the menu): old Macs in the browser |
| VoiceOver (⌘F5) | Screen Reader (⌘F5) |
| Preview | Showcase (opens PDFs and pictures on double-click; select and copy text in photos) |
| Photo Booth | Snap Box: photos, photo strips and videos with effects |
| Dictionary (⌃⌘D) | Dictionary (select a word, ⌃⌘D) |
| Clipboard history (macOS 26 and newer) | Open Loupe (⌘ Space), then ⌘4 |
| Startup Disk | Settings › General › Startup Disk |
| Front Row (until 2011) | Couch Cinema: movies, music and photos in full screen, also with the old Apple Remote |
| Messages | Bottle Post: read and answer SMS and iMessage from your iPhone (pair it over Bluetooth; new messages only, no pictures; Macs with Bluetooth 4.0, roughly 2011/2012 and later) |
| Notes | Slip Box (folders, pictures, checklists; your iCloud notes stay under “iCloud Notes”) |
| Scrapbook (1984 to Mac OS 9) | Scrapbook: drag texts, pictures and links in or press ⌘V, and drag them out again when needed |
| Change an icon (Get Info › paste icon) | Button Press: make your own pixel icon or “Use an app as a template”, then “Use in the system”. All at once: “Convert all apps” |
| App Store | App Store (in the menu), plus Picker for programs from GitHub |
| System Preferences | Settings (in the menu) |
| Safari | Firefox |
| Calendar | Calendar: events and tasks from iCloud, Google, Microsoft, Nextcloud, subscriptions and files |
| Mail, Contacts | Thunderbird |
| Pages, Numbers, Keynote | LibreOffice Writer, Calc, Impress |
| Software Update | Software Update (Apple menu, one click on “Update Now”) |

The keyboard shortcuts are the same as on a Mac: Cmd+C copy, Cmd+V paste, Cmd+Q quit, Cmd+Tab switch apps. Special characters work as usual with the Option key.

## Updates

boskoop tells you by itself when updates are ready. Then one click is enough: **Apple menu › Software Update › "Update Now"**, no password. You can keep working meanwhile. If you'd rather not think about it, turn on "Update automatically" there. "Update History" shows what was new and when.

## Help

The full description of all features and a list of Mac models is in the [guide](GUIDE.md). You can ask questions and report problems on [macfixer.org](https://macfixer.org) or as an [issue on GitHub](https://github.com/miccitant/boskoop/issues), in English or German. Please say which Mac you have.
