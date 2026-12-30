# boskoop FAQ

[Deutsch](FAQ.md) · **English**

Your question is missing? Ask it in the [Discussions](https://github.com/miccitant/boskoop/discussions). In boskoop you also find everything in the **apple menu › Help & Feedback**.

## Before you switch

### What is boskoop?
A free operating system for old Intel Macs that no longer get a new macOS. Under the hood it's Linux Mint; on top is everything you know from the Mac: dock, menu bar, ⌘ keys, trackpad gestures, Loupe (like Spotlight) and a migration assistant for your data.

### Does it cost anything?
No. boskoop is free and open source (GPL 3.0), with no ads and no account.

### Does boskoop run on my Mac?
MacBook, MacBook Air and MacBook Pro from 2009 to 2015 are ideal. iMac (2009–2017), Mac mini (2009–2014) and Mac Pro (2009–2013) should work but are still untested. Macs from 2006 to 2008 run experimentally (tested on a white early-2008 MacBook). Macs with a T2 chip (2018 and later) or Apple silicon (M1 and newer) don't work. Details are in the [model list](MODELLE.en.md).

### Can I try boskoop without changing anything?
Yes. Started from the USB stick, everything runs in memory. Nothing on your Mac changes. Only installing erases the drive.

### Can I install boskoop on an external disk and keep macOS?
Yes, from boskoop 22.3.4. Start the Mac from the stick and double-click **"Install to External Disk"**. boskoop then goes onto the external disk completely, including the boot part, and the built-in disk stays untouched. To start it, hold ⌥ at power-on and choose "EFI Boot". Without ⌥, macOS starts as usual. The disk also starts on other Intel Macs. Step by step: [guide](GUIDE.md#installing-to-an-external-disk-macos-stays).

### How do I keep my data?
Simple, in three steps:
1. **Back up first:** plug an external drive into the Mac, turn on **Time Machine** in System Settings and wait until "Latest backup" shows today's date.
2. **Unplug the drive, then install.** That way nothing can happen to your backup.
3. **Bring your data back:** in boskoop, plug the drive back in and open **"Import Data from Mac"**. Documents, photos, music, mail, contacts, calendars and bookmarks come back.

Your backup is only read. Two limits: Time Machine backups work up to macOS 10.15 Catalina, and drives encrypted with FileVault must be decrypted on the Mac first.

### I skipped the import in the Welcome tour. Can I do it later?
Yes, any time and as often as you like: press ⌘ + Space and type "migration", in Fruit Basket, or in System Settings > General, then open "Import Data from Mac". Files already brought over are not copied twice.

### And my passwords?
Export them on the Mac (Safari › Settings › Passwords › Export) and import the file into KeePassXC, which is already installed. Then delete the exported file.

### Can I go back to macOS?
Yes. Hold ⌥⌘R while turning the Mac on, and Internet Recovery reinstalls macOS. Then restore your data from the Time Machine backup. Very old Macs need a macOS installer stick for this.

### How long does it take?
About an hour, plus download time (about 4 GB). The [step-by-step guide](HOW-TO.md) walks you through it.

## Everyday use

### Which apps are included?
Firefox, Thunderbird for mail and contacts, our own Calendar for iCloud, Google, Microsoft and Nextcloud, LibreOffice for documents, spreadsheets and presentations (it also opens Pages, Numbers and Keynote files), Showcase for PDFs and images, Slip Box for notes, Snap Box for photos with the camera, Couch Cinema for movies, photos and music in full screen, KeePassXC for passwords and Carrier Pigeon (LocalSend) instead of AirDrop. Thousands more are free in boskoop's App Store.

### How do I get my iCloud or Google events into the Calendar?
Open Calendar and add the account. **iCloud** needs an app-specific password from Apple, the assistant takes you there. You sign in to **Google** in the browser. Microsoft, Nextcloud, subscriptions and .ics files work too. Two things to know: large iCloud calendars can take a quarter of an hour or a little longer the first time, after that it's quick. And iCloud doesn't share Apple's reminders with other apps. If your events are in Thunderbird, Calendar can bring them over.

### How do I put widgets on the desktop?
Right-click the desktop, “Edit Widgets …”, then click a widget or drag it over. The same widgets also fit on the Windowsill, which appears on top of everything like Dashboard used to (⌥ F3).

### I found a program on GitHub. How do I install it?
With **Picker** (apple icon, in the Fruit Basket or in the App Store under "Get from GitHub …"): copy the address in your browser, open Picker, click "Get". It finds the right version itself, puts the program in the Fruit Basket and the Dock and keeps it up to date. If the program only exists for Mac, Windows or as source code, it tells you honestly. You never need a terminal for this.

### Is there Microsoft Office, Photoshop or iMovie?
Not as desktop apps. Microsoft 365 and Google Docs work in the browser. Instead of Photoshop there's GIMP or Krita, instead of iMovie Kdenlive or Shotcut, all free in the App Store.

### Does it work with my iPhone?
Yes. Plug in the iPhone, tap "Trust" on it, and your photos are imported. Swap files and photos wirelessly with “Share with iPhone”: scan a QR code with the iPhone camera, no app needed. It's even easier with LocalSend (free in the iPhone App Store). Open iCloud Photos, Drive and Notes in the browser.

### Does boskoop get updates?
Yes. boskoop is based on Linux Mint 22.3, which gets security updates until 2029. They are free and take one click: Apple menu › Software Update › "Update Now". The Mac tweaks survive them.

boskoop itself keeps improving too: new versions of the Apple menu, System Settings, the welcome tour and all other boskoop programs arrive the same way, together with the Mint updates. boskoop 22.3.3 and later have this built in. If you installed boskoop 22.3, 22.3.1 or 22.3.2, switch it on once, no Terminal needed: [download this file](https://miccitant.github.io/boskoop/boskoop-updates-einschalten.deb), double-click it in your Downloads folder, click "Install" and enter your password.

No reinstall needed, and your own settings stay as they are.

### Will the genie effect, Dock stacks or calm scrolling get lost in an update?
No. boskoop changes a few Mint programs (Dock, windows, Sniffer, trackpad and a few more). GitHub builds these versions ready-made for us and serves them with priority over Mint. Every 6 hours it checks whether Mint has something new and rebuilds, Mint's security fixes included. If a tweak ever stops fitting, we get an alarm, and you simply keep the previous version until it's fixed. You don't have to do anything. More: [updates explained](UPDATES.en.md).

### Do I need antivirus software?
No. Keep boskoop up to date and you're well protected. The firewall is already on.

### The fan is loud and the battery doesn't last.
Click the speedometer top right and choose "Quiet". The battery charges only to 80 % on purpose to protect it. For a long trip, set it to 100 % in System Settings under Battery.

## Help and contributing

### Where do I get help?
In the **apple menu › Help & Feedback**, in this FAQ, in the [guide](HOW-TO.md) and in the [GitHub Discussions](https://github.com/miccitant/boskoop/discussions), where we and other boskoop users answer.

### How do I report a bug or a wish?
With the [forms](https://github.com/miccitant/boskoop/issues/new/choose): 🍏 Like on the Mac?, 💡 Feature request, 🐞 Bug. You need a free GitHub account. English or German, in your own words.

### I can't program. Can I still help?
Absolutely. What helps most: test your Mac ([tester checklist](TESTEN.md#english)), show your revived Mac in the [gallery](GALERIE.md), translate boskoop or improve the guides. More in [Contributing](../CONTRIBUTING.md#english) and the [beginner tasks](https://github.com/miccitant/boskoop/labels/good%20first%20issue).

### What's next?
See the [roadmap](../ROADMAP.md#english).

### Why is it called "boskoop"?
The Macintosh is named after an apple variety. The Boskoop is one too: old, robust and still good. That's what an old Mac should become.

### Is boskoop an Apple product?
No. boskoop is an independent project from Vienna and not affiliated with Apple Inc. or the Linux Mint team.
