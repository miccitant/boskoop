# How boskoop keeps its Mac tweaks through updates

[Deutsch](UPDATES.md)

In short: **you don't have to do anything.** You install updates with one click, like on a Mac: **Apple menu > Software Update > Update Now**. boskoop also tells you by itself when updates are ready. The Dock, windows, Sniffer and trackpad stay the way you know them from boskoop.

## What is this about?

To make boskoop feel like a Mac, we changed a few Linux Mint programs a little:

- the **Dock** (folders as stacks, calm bouncing while an app opens)
- the **window manager** (genie effect, green button, ⌘Tab with Q and H, soft opening and closing)
- the **Sniffer**, our file manager (dimmed hidden files, Quick Look with the space bar, renaming)
- the **trackpad** (calm scrolling, tap to click everywhere)
- the **desktop**, the **Fruit Basket** and the **menu bar**

Every now and then Linux Mint ships its own updates for exactly these programs. Without precautions such an update would replace the boskoop version with the plain Mint version, and suddenly the genie effect or the Dock stacks would be gone.

## How boskoop solves it

**1. Built ready-made instead of tinkered on your Mac.** GitHub builds the changed programs for us, on a machine with exactly the Linux Mint 22.3 you have. Your Mac just downloads the finished result, like any other update. That saves your old Mac time, power and disk space.

**2. boskoop comes first.** When a program is offered by both Linux Mint and boskoop, your Mac takes the boskoop version. Linux Mint does the same with programs it changes compared to Ubuntu. When Mint ships a new version, your boskoop version stays installed until the new boskoop version is ready. There is no moment where something is missing.

**3. GitHub checks every 6 hours.** If Mint has renewed one of these programs, GitHub rebuilds the boskoop version on top of the new one. So Mint's security fixes are included (after the trial run from point 6).

**4. An alarm when something doesn't fit.** If Mint changes a program so much that our tweak no longer fits, GitHub alerts us right away. Until then you simply keep the previous, working version and notice nothing. We fix the tweak, then the update arrives as usual.

**5. The guard as a safety net.** After every update the boskoop guard checks that everything is still in place: trackpad, Sniffer, boot logo, Wi-Fi driver, memory setting. If something is missing it first fetches the ready-made version from the boskoop package repository. It only builds anything itself if the repository can't be reached.

**6. A few days on trial first.** Every new boskoop update first goes only to test Macs (the early channel) and reaches everyone by itself after 3 days. If a problem shows up, the update is held before it gets to you. Urgent fixes can go to everyone at once. Want to help test? Apple menu > Software Update > "Early updates".

## What does this mean for you?

- Install updates with one click via Apple menu > Software Update, no password. That's all. If you like, switch on "Update automatically" there.
- What was updated when, and what was new, is listed there under "Update History".
- Your Mac tweaks stay, even after big Mint updates.
- You keep getting security updates until 2029.
- Installed boskoop 22.3, 22.3.1 or 22.3.2? Then switch on boskoop updates once, otherwise you won't get any of this: [here's how](../README.en.md#switch-on-updates). From 22.3.3 on it is built in.

## If an update ever causes trouble

**Back up first.** boskoop can back up the state of the system before every update: Apple menu > Software Update > "Back up before updates". If you have already set up Preserves, this is on by itself. The last two states are kept. The first backup needs as much space as the system (usually 10 to 15 GB), each later one only what changes.

**Go back, even if the Mac no longer starts.** Turn on the Mac and hold down the **R** key after the startup sound. "Rescue Mac" opens, no stick needed. Use the arrow keys and Return to restore an earlier state, repair an interrupted update or check the disk. Your own files stay unchanged. If startup gets stuck, the Mac shows a startup menu with this entry by itself the next time you turn it on. If the Mac is still running, you can also get there with the "Rescue Mac" app.

boskoop sets up the rescue system by itself a few minutes after startup. It doesn't work with an encrypted disk, or if the disk itself is broken. The rescue stick helps then. Bluetooth keyboards don't work there: connect a USB keyboard to an iMac or Mac mini.

## Questions

**Is this safe?** Yes. Everything from the boskoop package repository is digitally signed. Your Mac checks the signature on every update, just like with Linux Mint itself. What gets built is out in the open in this repository.

**Can I go back to the plain Mint version?** Yes. Each of these tweaks can be undone (for advanced users: the `zurueck.sh` script in the matching folder under [programme](../programme)). Then you get the Mint version of that program again, and it stays that way after updates.

**What if boskoop goes away one day?** Then your Mac stays a normal Linux Mint 22.3 and keeps getting its updates.

---

For developers: how this works technically (build in a Mint container, pin priority 990, alarm issues labelled `paketbau`) is described in [paket/angepasst/LIESMICH.md](../paket/angepasst/LIESMICH.md) (German).
