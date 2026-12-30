<img src="iso/boskoop-schriftzug-hell.svg" width="360" alt="boskoop">

# boskoop

[Deutsch](README.md) · **English**

**Give an old Intel Mac (MacBook, iMac, Mac mini, mainly 2009–2015) a second life with Linux, and keep the Mac feel.**

> [!IMPORTANT]
> **Already installed boskoop 22.3, 22.3.1 or 22.3.2?** Please switch on boskoop updates once. Otherwise you won't get the improvements to boskoop. It takes a minute: [here's how](#switch-on-updates).

boskoop is a ready-to-use Linux for Intel Macs that no longer get a current macOS. It is based on Linux Mint 22.3 Xfce. It looks like a Mac, the keys work like on a Mac, and a migration assistant brings over your data from the old Mac or from a Time Machine backup.

**[⬇️ Download boskoop](https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso)** · **[🌱 Make the stick: Seedling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** · [How-to](docs/HOW-TO.md) · [♥ Donate](#support-boskoop)

boskoop speaks **English and German**: its own apps follow the language you choose during installation. With any other language they appear in English, while the rest of the system (Linux Mint) uses your language.

![Desktop with dock and menu bar](docs/bilder/22.3.2/02-schreibtisch.jpg)

| | |
|---|---|
| ![Apple menu](docs/bilder/22.3.2/04-apfelmenue.jpg) | ![Spotlight](docs/bilder/22.3.2/07-spotlight-treffer.jpg) |
| Apple menu with Mac shortcuts | Loupe with ⌘ + Space (like Spotlight) |
| ![Dock stack](docs/bilder/22.3.2/11a-dock-stapel-faecher.jpg) | ![Mission Control](docs/bilder/22.3.2/13a-mission-control.jpg) |
| Folders in the dock as stacks | Bird's Eye (like Mission Control) |
| ![System Settings](docs/bilder/22.3.2/06c-systemeinstellungen-schreibtisch-dock.jpg) | ![Welcome tour](docs/bilder/22.3.2/03i-willkommen-extras.jpg) |
| System Settings like on a Mac | Welcome tour with Mac extras |
| ![Widgets on the desktop](docs/bilder/widgets/schreibtisch.jpg) | ![Widget library](docs/bilder/widgets/bibliothek.jpg) |
| Widgets on the desktop (shown in German) | 43 widgets to choose from |
| ![Calendar with iCloud, Google and more](docs/bilder/programme/kalender.jpg) | ![Slip Box (like Notes)](docs/bilder/programme/zettelkasten.jpg) |
| Calendar with iCloud, Google and more (shown in German) | Slip Box (like Notes) |
| ![Showcase (like Preview)](docs/bilder/programme/schaukasten.jpg) | ![Snap Box (like Photo Booth)](docs/bilder/programme/knipskiste.jpg) |
| Showcase (like Preview) | Snap Box (like Photo Booth) |
| ![Couch Cinema (like Front Row)](docs/bilder/programme/sofakino.jpg) | ![Scrapbook like in 1984](docs/bilder/programme/sammelalbum.jpg) |
| Couch Cinema (like Front Row) | Scrapbook like in 1984 |

More screenshots and short videos of all features: [presentation](https://github.com/miccitant/boskoop/tree/claude/praesentation-22-3-2/docs/praesentation)

## Getting boskoop

You don't need any Linux knowledge, and you don't have to type commands.

> [!TIP]
> **Easiest on a Mac: [Seedling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (145 KB). Our small Mac app downloads boskoop, checks it and makes the stick, all in one. macOS 10.9 and newer, no Terminal, no balenaEtcher. That takes care of steps 2 and 3. [More about Seedling](programme/setzling/LIESMICH.md#english)
>
> **New, for Linux too** (please test): [Setzling-Linux.deb](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.deb) for Ubuntu, Linux Mint, Debian · [Setzling-Linux.rpm](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling-Linux.rpm) for Fedora, openSUSE. [More](programme/setzling-linux/LIESMICH.md)

1. **Back up your data**, for example with Time Machine. Installing erases macOS.
2. **Download boskoop:** [download boskoop-22.3.4.iso](https://pub-eedca3772b6a436a827a19651e6e90bb.r2.dev/aktuell/boskoop.iso) (about 4 GB, fast in Europe too). Other locations: [SourceForge](https://sourceforge.net/projects/boskoop/files/latest/download) · [archive.org](https://archive.org/download/boskoop-22.3.4/boskoop-22.3.4.iso) · [torrent](https://archive.org/download/boskoop-22.3.4/boskoop-22.3.4_archive.torrent).
3. **Write it to a USB stick** (8 GB or more) on a Mac easiest with **[Seedling](https://github.com/miccitant/boskoop/releases/download/setzling/Setzling.zip)** (see above), otherwise with the free tool [balenaEtcher](https://etcher.balena.io). On macOS 10.15 (Catalina) its icon is crossed out; use [balenaEtcher 1.19.25](https://github.com/balena-io/etcher/releases/download/v1.19.25/balenaEtcher-1.19.25-x64.dmg) there. On macOS 10.14 and older, use Seedling. Step by step with checksum: [How-to](docs/HOW-TO.md).
4. **Start from the stick:** turn on the Mac, hold the Option key (⌥) right away, choose "EFI Boot", then "Start boskoop … - English" (the second entry; the first one starts in German). Now you can try everything without changing your Mac.
5. **Install:** double-click "Install boskoop 22.3.4" on the desktop and follow the questions.
6. **Bring your data back** with the migration assistant in the welcome tour.

**Keep macOS?** boskoop can also be installed on an external disk that starts with ⌥. The built-in disk stays untouched: [how it works](docs/GUIDE.md#installing-to-an-external-disk-macos-stays).

**Every step explained in detail: [step-by-step guide for Mac users](docs/HOW-TO.md)** · Full description of all features: [guide](docs/GUIDE.md)

**Something doesn't work like on the Mac, or something is missing? [Suggest a feature or ask a question](https://github.com/miccitant/boskoop/issues/new/choose)** (free GitHub account needed)

The same file is also on [SourceForge](https://sourceforge.net/projects/boskoop/files/latest/download) and **archive.org** ([ISO](https://archive.org/download/boskoop-22.3.4/boskoop-22.3.4.iso) · [torrent](https://archive.org/download/boskoop-22.3.4/boskoop-22.3.4_archive.torrent), resumes after an interruption · [page](https://archive.org/details/boskoop-22.3.4)).

SHA-256 checksum of the ISO (version 22.3.4, German and English):

```
449bea34ea0cce700b98188e4d8e25b6229973e479d525ebbaec8b039588081b  boskoop-22.3.4.iso
```

Older versions (such as 22.3, German only) stay in the [file list on SourceForge](https://sourceforge.net/projects/boskoop/files/).

### Updates

Linux Mint and boskoop itself get updates with one click, no reinstall needed: **Apple menu › Software Update › "Update Now"**. boskoop tells you when something is ready and updates by itself if you like. boskoop's own programs come from the [boskoop package repository](https://miccitant.github.io/boskoop/). boskoop 22.3.3 and later have this built in.

#### Switch on updates

Only needed if you installed **boskoop 22.3, 22.3.1 or 22.3.2**. Do it once, never again:

1. **[Download this file](https://miccitant.github.io/boskoop/boskoop-updates-einschalten.deb)** (boskoop-updates-einschalten.deb).
2. **Double-click it in your Downloads folder.**
3. **Click "Install"** and enter your password (the one you log in with).

After about a minute it is done, no Terminal needed. From then on new boskoop versions arrive through Software Update, together with the Mint updates. No reinstall needed, your files and your own settings stay as they are. Something not working? [Tell us](https://github.com/miccitant/boskoop/issues/new/choose).

Why your Mac tweaks survive updates: [updates explained](docs/UPDATES.en.md). Repository internals: [paket/LIESMICH.md](paket/LIESMICH.md) (German)

## Where boskoop beats macOS on old Macs

- **Security updates until April 2029**, for free. Apple stopped updating a 2013 MacBook in 2023. System Settings > General > About shows how many years your model gains.
- **Stay fast:** General > Speed shows what is slowing the Mac down and how long startup takes, and **“Make me fast”** speeds it up again.
- **Battery report like on the iPhone:** battery level over the last 24 hours, maximum capacity, cycle count, an honest time remaining based on your average use, plus charge limit and Quiet mode.
- **Privacy out of the box:** no account needed, no telemetry, ad and tracker blocker in Firefox and Chrome, an overview of which program may use the camera, microphone, internet and files.
- **Screen Time without an Apple account:** times and filters per child, everything stays on the Mac.
- **Move over in one go:** photos, mail, contacts, bookmarks and passwords from the old Mac.
- **Rescue a Mac:** the boskoop stick is also a rescue stick: save files, fix startup problems, restore earlier states.

## What's inside

- **Mac look:** WhiteSur theme (dark), dock at the bottom (Plank), top bar with a global app menu
- **Boot screen:** like on a Mac, just the light pixel apple with three loading dots appears while starting and shutting down (instead of Linux Mint).
- **Apple-style menu top left:** About This Mac, System Settings, App Store, Applications, Force Quit ⌥⌘⎋, Sleep, Restart, Shut Down, Lock Screen ⌃⌘Q, Log Out ⇧⌘Q. Start apps from the dock (“Fruit Basket” icon, like Launchpad).
- **Mac-style shortcuts in menus:** ⌘S instead of Ctrl+S, ⌥ instead of Alt, ⇧ instead of Shift
- **Mac shortcuts** with Cmd (Toshy): Cmd+C/V, Cmd+Tab, Cmd+Q, Ctrl+Option+Cmd+power button to shut down; Option key for special characters. Apple keyboards get the Mac layout automatically on first start.
- **Trackpad:** natural scrolling, calmer than usual on Linux and with Mac-like momentum scrolling ("Schwung"), tap to click, two-finger right-click, gestures (Touchégg)
- **Sniffer (files, like the Finder; Thunar):** hidden files are shown dimmed, like on a Mac; **Space** shows Quick Look (images, PDFs, text, videos), plus columns (⌘3), gallery (⌘4), tags, a toolbar you can customise and "Share" in the right-click menu. Its own icon, a two-tone pixel face with sunglasses, instead of a copy of the Apple Finder
- **Mac habits:** **⌘ Space** Loupe like Spotlight (apps, files, calculations), **⇧⌘3/4/5** screenshots on the Desktop, **Bird's Eye** like Mission Control with three fingers, F3 or hot corners, **Carrier Pigeon** (LocalSend) instead of AirDrop, **Candlelight** instead of Night Shift, Timeshift as **Preserves** (backups like Time Machine). Why own names: [eigene-namen](programme/eigene-namen/LIESMICH.md) ([details](programme/mac-gewohnheiten/LIESMICH.md))
- **Our own apps, familiar from the Mac:**
  - **[Calendar](programme/kalender/LIESMICH.md):** events and tasks from iCloud, Google, Microsoft, Nextcloud, subscriptions and files (iCloud doesn't share Apple's reminders)
  - **[Slip Box](programme/notizen/LIESMICH.md)** like Notes: folders, pictures, checklists, stored as ordinary files
  - **[Showcase](programme/schaukasten/LIESMICH.md)** like Preview: mark up, sign and arrange PDFs and pictures, copy text from photos
  - **[Snap Box](programme/knipskiste/LIESMICH.md)** like Photo Booth: photos, photo strips and videos with 27 effects
  - **[Couch Cinema](programme/kino/LIESMICH.md)** like Front Row: movies, music and photos in full screen, also meant for the old Apple Remote
  - **[Scrapbook](programme/sammelalbum/LIESMICH.md)** like in 1984: drag texts, pictures and links in and out again
- **43 widgets** for the desktop and the **Windowsill** (like Dashboard), in up to four sizes ([see them all](docs/bilder/widgets/alle.jpg))
- **Two icon sets:** Pixels or "Polished", to choose in the welcome tour and under Appearance
- **Several displays like on a Mac:** plug in, arrange, each has its own menu bar
- **Update-proof:** the Dock, windows, Sniffer and trackpad keep their Mac tweaks even after Mint updates. GitHub builds the tweaked programs ready-made and checks every 6 hours for new Mint versions; the boskoop guard is only a safety net ([how it works](docs/UPDATES.en.md))
- **Battery charge limit** (laptops): stops charging at 80 % via the Apple SMC (small tool `smc-akku`), to spare old batteries. Also for MacBooks from 2006 to 2008, there via the battery bus (measured on an early 2008 MacBook)
- **Fan control** (mbpfan), **zram** for little RAM, **GameMode** for games
- **FaceTime HD camera of 2013-2017 MacBooks:** Linux has no driver for it. After login boskoop offers to set it up (community driver facetimehd, firmware straight from Apple), see [The built-in camera](docs/KAMERA.md#english). It also explains how to switch on the iSight of Macs from 2006 to 2008.
- **Energy mode Quiet / Balanced / Power:** speedometer icon at the top right. "Quiet" throttles processor and graphics so the fan stays almost silent; "Balanced" gives full power for short bursts (app launch, page load) and only caps sustained load; "Power" gives full performance. Adapts to the processor of each Mac (Core 2 Duo from 2006 to Core i from 2017), see [Energy and fans](docs/ENERGIE.md#english).
- **Wi-Fi driver** for Broadcom chips, APFS read support
- **Welcome tour** with a device check: adjusts effects, scaling (Retina or normal) and disk tuning to the model
- **Migration assistant:** reads Time Machine (HFS+), the Mac disk (HFS+/APFS) or a folder; converts Apple Mail, contacts, calendars and bookmarks. The Mac drive is only read, never changed.

## Which Macs?

boskoop is meant for every Intel Mac that no longer gets a current macOS:

- **MacBook, MacBook Air and MacBook Pro 2009–2015:** this is what boskoop is made for. Tested on a 13" MacBook Pro, late 2013 and mid 2012.
- **iMac (2009–2017), Mac mini (2009–2014) and Mac Pro (2009–2013):** should run just as well, but are not tested yet. **Testers wanted!**
- **Macs from late 2006 to 2008:** experimental, testers wanted. Tested on a white 13" MacBook, early 2008.
- **Every model one by one**, marked “tested” or “should work”, with known limits: [model list](docs/MODELLE.en.md).
- **Not recommended:** MacBooks from 2016 on (Touch Bar, T1 chip). **Doesn't work:** Macs with a T2 chip (2018 and later) and Macs with Apple silicon (M1 and newer).

On an iMac, Mac mini or Mac Pro only the laptop parts drop out: the battery limit and the trackpad tour don't appear there. Does boskoop run on your Mac? Add it to the [model list](docs/MODELLE.en.md) or tell us through the [form](https://github.com/miccitant/boskoop/issues/new/choose).

## Why "boskoop"?

The Macintosh is named after an apple variety. Boskoop is one too: an old, sturdy variety that keeps well and still tastes good. That's what an old Mac should become.

The logo is a stepped diamond like in a woven kilim, with a blocky pixel apple inside. The pixel apple is by **Heidi Trimmel**, thank you! The name is written in lowercase: **boskoop**.

## For advanced users

The ISO is built by a shell script from the official Linux Mint ISO (`iso/iso-bauen.sh`), so it is reproducible. Single parts, such as the battery limit or the global menu for Xfce, can also be installed on an existing Linux Mint Xfce. See the folder overview in the [German README](README.md#für-fortgeschrittene).

## Contributing

You don't need to be a programmer to help. [**Suggest a feature or ask a question**](https://github.com/miccitant/boskoop/issues/new/choose) offers three simple forms:

- **🍏 Like on the Mac?** "On the Mac I did it this way. How do I do it in boskoop?"
- **💡 Feature request:** something is missing in boskoop, or could be easier.
- **🐞 Something doesn't work:** a bug.

English or German, in your own words. Reports of which Mac models it does or doesn't run on help the most, especially from iMac, Mac mini and Mac Pro owners: add yours to the [model list](docs/MODELLE.en.md). All ways to help, including translating and code: [CONTRIBUTING.md](CONTRIBUTING.md#english).

- **❓ [FAQ](docs/FAQ.en.md)** and **💬 [Discussions](https://github.com/miccitant/boskoop/discussions)** for anything still open
- **📋 [Tester checklist](docs/TESTEN.md#english):** test from the USB stick in 15 minutes; testers are credited in the model list
- **📸 [My Mac lives again](docs/GALERIE.md#english):** show your revived Mac with a photo
- **🌱 [Beginner tasks](https://github.com/miccitant/boskoop/labels/good%20first%20issue):** translating, wallpapers, pixel icons, guides, no programming needed
- **🧭 [Roadmap](ROADMAP.md#english):** what's coming next

Inside boskoop you find all of this in the **apple menu › Help & Feedback**.

Want boskoop in your language? The texts of boskoop's own apps are in `sprachen/` (gettext `.po` files). See [sprachen/README.md](sprachen/README.md) for how to add a language.

## Support boskoop

boskoop is free and will stay free. It takes a lot of spare time to make. If you like boskoop and want to give something back, I'm glad about any donation, however small:

**[♥ Donate to boskoop (Ko-fi)](https://ko-fi.com/supportboskoop)**: card, PayPal or Apple Pay, one-off or monthly, no account needed. All ways, including bank transfer: [macfixer.org/en/apps/boskoop/donate](https://macfixer.org/en/apps/boskoop/donate/)

Inside boskoop: **apple menu › Help & Feedback › Donate to boskoop**, or in **About This Mac**. Telling others about boskoop or contributing (see above) helps just as much.

## License

Own code: **GNU GPL v3** (see [LICENSE](LICENSE)). Bundled third-party software keeps its own license, see [THIRD-PARTY.md](THIRD-PARTY.md).

boskoop is an independent project. It is not affiliated with or endorsed by Apple Inc. or the Linux Mint team. "Mac", "MacBook", "Finder", "Spotlight", "Mission Control", "Launchpad", "Night Shift", "Time Machine", "AirDrop" and "VoiceOver" are trademarks of Apple Inc. and are only named for comparison.
