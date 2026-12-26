# Which Macs does boskoop run on?

[Deutsch](MODELLE.md) · **English**

boskoop is meant for every Intel Mac that no longer gets a current macOS. Every model is listed here: what is tested, what should work and where it falls short.

| | Meaning |
|---|---|
| ✅ tested | runs on a real Mac of this model, see “Tested by” |
| 🟢 should work | not tested yet, but the same hardware as Macs boskoop runs on |
| 🧪 experimental | Macs from 2006 to 2008: old hardware, starts from boskoop 22.3.2, barely tried yet |
| ⚠️ with limits | starts, but important parts are missing (see “Notes”) |
| ❌ doesn't work | boskoop doesn't run on this Mac |

**To be honest:** so far boskoop has been tested on three Macs: a 13" MacBook Pro from late 2013 (MacBookPro11,1), a 13" MacBook Pro from mid 2012 (MacBookPro9,2) and a white 13" MacBook from early 2008 (MacBook4,1). Everything marked 🟢 is an informed estimate, not a promise.

**Testers wanted:** try boskoop from the USB stick, nothing on the Mac changes. 📋 [Tester checklist: test in 15 minutes](TESTEN.md#english) · [Send your result](https://github.com/miccitant/boskoop/issues/new?template=4-modell.yml). As a thank-you, you're credited under “Tested by”.

**Which model do I have?** On the Mac: Apple menu › “About This Mac” › “More Info” or “System Report” (it shows the “Model Identifier”, for example MacBookPro11,1). In boskoop, the command `boskoop-info` shows it.

**Jump to:** [MacBook Pro 13"](#macbook-pro-13) · [MacBook Pro 15" and 17"](#macbook-pro-15) · [MacBook Air](#macbook-air) · [MacBook](#macbook) · [iMac](#imac) · [Mac mini](#mac-mini) · [Mac Pro](#mac-pro)

<a id="macbook-pro-13"></a>

## MacBook Pro 13"

| Model | Identifier | Status | Notes | Tested by |
|---|---|---|---|---|
| Mid 2009 | MacBookPro5,5 | 🟢 should work | NVIDIA 9400M. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| Mid 2010 | MacBookPro7,1 | 🟢 should work | NVIDIA 320M. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 2011 | MacBookPro8,1 | 🟢 should work | Intel HD 3000. With a hard disk: light mode, an SSD makes it much faster. |  |
| Mid 2012 | MacBookPro9,2 | ✅ tested | Intel HD 4000. Installed on a real Mac and in daily use (December 2026). With a hard disk: light mode, an SSD makes it much faster. | [@miccitant](https://github.com/miccitant) |
| Retina, Late 2012 / Early 2013 | MacBookPro10,2 | 🟢 should work | Intel HD 4000, Retina scales sharply by itself. |  |
| Retina, Late 2013 / Mid 2014 | MacBookPro11,1 | ✅ tested | Reference Mac, used every day. Wi-Fi (Broadcom), sound, trackpad, battery limit, fan, Retina scaling and sleep tested. FaceTime HD camera via [camera setup](KAMERA.md#english). | [@miccitant](https://github.com/miccitant) |
| Retina, Early 2015 | MacBookPro12,1 | 🟢 should work | Wi-Fi via the kernel driver brcmfmac. Force Touch trackpad: clicking works, pressure levels don't. FaceTime HD camera via [camera setup](KAMERA.md#english). |  |
| 2016, no Touch Bar | MacBookPro13,1 | ⚠️ with limits | Not recommended. Keyboard and trackpad via the kernel driver applespi. No sound without an extra driver. Camera still unclear. |  |
| 2016, Touch Bar | MacBookPro13,2 | ⚠️ with limits | Not recommended. Touch Bar stays dark: no Esc and F keys. Keyboard and trackpad via the kernel driver applespi. No sound without an extra driver. Camera still unclear. |  |
| 2017, no Touch Bar | MacBookPro14,1 | ⚠️ with limits | Not recommended. Keyboard and trackpad via the kernel driver applespi. No sound without an extra driver. Camera still unclear. |  |
| 2017, Touch Bar | MacBookPro14,2 | ⚠️ with limits | Not recommended. Touch Bar stays dark: no Esc and F keys. Keyboard and trackpad via the kernel driver applespi. No sound without an extra driver. Camera still unclear. |  |
| 2018 and later | MacBookPro15,2 … | ❌ doesn't work | T2 chip: Linux Mint doesn't start easily, keyboard, trackpad and sound are missing. |  |

<a id="macbook-pro-15"></a>

## MacBook Pro 15" and 17"

| Model | Identifier | Status | Notes | Tested by |
|---|---|---|---|---|
| 15" / 17", 2006 | MacBookPro1,1 · 1,2 | ❌ doesn't work | Core Duo processor (32-bit): Linux Mint no longer runs on it. |  |
| 15" / 17", Late 2006 | MacBookPro2,2 · 2,1 | 🧪 experimental | ATI Radeon X1600. Starts via boskoop's own 32-bit boot loader. Light mode (switches on by itself). |  |
| 15" / 17", Mid 2007 | MacBookPro3,1 | 🧪 experimental | The NVIDIA 8600M graphics of this series often fail (hardware fault). NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. Light mode (switches on by itself). |  |
| 15" / 17", Early 2008 | MacBookPro4,1 | 🧪 experimental | The NVIDIA 8600M graphics of this series often fail (hardware fault). NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. Light mode (switches on by itself). |  |
| 15", Late 2008 | MacBookPro5,1 | 🧪 experimental | Same hardware as the 2009 models. Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 17", Early 2009 | MacBookPro5,2 | 🟢 should work | Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 15", Mid 2009 (9400M + 9600M GT) | MacBookPro5,3 | 🟢 should work | Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 15", Mid 2009 (9400M only) | MacBookPro5,4 | 🟢 should work | NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 15" / 17", Mid 2010 | MacBookPro6,2 · 6,1 | 🟢 should work | Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 15" / 17", 2011 | MacBookPro8,2 · 8,3 | ⚠️ with limits | Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. The Radeon graphics of this series often fail (hardware fault, also under macOS). |  |
| 15", Mid 2012 | MacBookPro9,1 | 🟢 should work | Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. With a hard disk: light mode, an SSD makes it much faster. |  |
| 15" Retina, Mid 2012 / Early 2013 | MacBookPro10,1 | 🟢 should work | Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 15" Retina, Late 2013 / 2014 (Intel only) | MacBookPro11,2 | 🟢 should work | Hardware almost like the tested 13" MacBook Pro 2013. FaceTime HD camera via [camera setup](KAMERA.md#english). |  |
| 15" Retina, Late 2013 / 2014 (with NVIDIA) | MacBookPro11,3 | 🟢 should work | Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. FaceTime HD camera via [camera setup](KAMERA.md#english). |  |
| 15" Retina, Mid 2015 (Intel only) | MacBookPro11,4 | 🟢 should work | Wi-Fi via the kernel driver brcmfmac. Force Touch trackpad: clicking works, pressure levels don't. FaceTime HD camera via [camera setup](KAMERA.md#english). |  |
| 15" Retina, Mid 2015 (with AMD) | MacBookPro11,5 | 🟢 should work | Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. Wi-Fi via the kernel driver brcmfmac. Force Touch trackpad: clicking works, pressure levels don't. FaceTime HD camera via [camera setup](KAMERA.md#english). |  |
| 15", 2016 / 2017 | MacBookPro13,3 · 14,3 | ⚠️ with limits | Not recommended. Touch Bar stays dark: no Esc and F keys. Keyboard and trackpad via the kernel driver applespi. No sound without an extra driver. Two graphics chips: Linux always uses the powerful one (warmer, shorter battery life). boskoop doesn't switch to Intel graphics yet. Camera still unclear. |  |
| 2018 and later | MacBookPro15,1 … | ❌ doesn't work | T2 chip: Linux Mint doesn't start easily, keyboard, trackpad and sound are missing. |  |

<a id="macbook-air"></a>

## MacBook Air

| Model | Identifier | Status | Notes | Tested by |
|---|---|---|---|---|
| 13", Early 2008 | MacBookAir1,1 | 🧪 experimental | Intel GMA X3100, slow small hard disk. Often only 2 GB of memory: light mode. |  |
| 13", Late 2008 / Mid 2009 | MacBookAir2,1 | 🟢 should work | NVIDIA 9400M. Often only 2 GB of memory: light mode. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 11" / 13", Late 2010 | MacBookAir3,1 · 3,2 | 🟢 should work | NVIDIA 320M. Models with 2 GB: light mode. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 11" / 13", Mid 2011 | MacBookAir4,1 · 4,2 | 🟢 should work | Intel HD 3000. Models with 2 GB: light mode. |  |
| 11" / 13", Mid 2012 | MacBookAir5,1 · 5,2 | 🟢 should work | Intel HD 4000. |  |
| 11" / 13", 2013 / 2014 | MacBookAir6,1 · 6,2 | 🟢 should work | Hardware almost like the tested 13" MacBook Pro 2013. FaceTime HD camera via [camera setup](KAMERA.md#english). |  |
| 11", 2015 | MacBookAir7,1 | 🟢 should work | FaceTime HD camera via [camera setup](KAMERA.md#english). |  |
| 13", 2015 / 2017 | MacBookAir7,2 | 🟢 should work | FaceTime HD camera via [camera setup](KAMERA.md#english). |  |
| 2018 and later | MacBookAir8,1 … | ❌ doesn't work | T2 chip: Linux Mint doesn't start easily, keyboard, trackpad and sound are missing. |  |

<a id="macbook"></a>

## MacBook

| Model | Identifier | Status | Notes | Tested by |
|---|---|---|---|---|
| 13" white, 2006 | MacBook1,1 | ❌ doesn't work | Core Duo processor (32-bit): Linux Mint no longer runs on it. |  |
| 13", Late 2006 | MacBook2,1 | 🧪 experimental | Intel GMA 950. Starts via boskoop's own 32-bit boot loader. Light mode (switches on by itself). |  |
| 13", Late 2007 | MacBook3,1 | 🧪 experimental | Intel GMA X3100. Starts via boskoop's own 32-bit boot loader. Light mode (switches on by itself). |  |
| 13", Early 2008 | MacBook4,1 | ✅ tested | Intel GMA X3100. Installed on a real Mac and in daily use (December 2026, with 4 GB and SSD). 64-bit EFI, starts normally; the first start from the stick takes about 3 minutes. Wi-Fi (Broadcom BCM4321) works out of the box from boskoop 22.3.5. Light mode (switches on by itself). Battery: boskoop brings a repaired driver, the kernel's own one lets the battery level freeze. Charge limit via the battery bus (stops at e.g. 80 %, charges again below 75 %; measured on the device, from driver 1.2). The iSight needs Apple's firmware (Snap Box downloads it). | [@miccitant](https://github.com/miccitant) |
| 13" aluminum, Late 2008 | MacBook5,1 | 🧪 experimental | NVIDIA 9400M. Same hardware as the 2009 models. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. |  |
| 13" white, Early / Mid 2009 | MacBook5,2 | 🟢 should work | NVIDIA 9400M. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. Light mode (switches on by itself). |  |
| 13" unibody white, Late 2009 | MacBook6,1 | 🟢 should work | NVIDIA 9400M. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. Light mode (switches on by itself). |  |
| 13" unibody white, Mid 2010 | MacBook7,1 | 🟢 should work | NVIDIA 320M. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. Light mode (switches on by itself). |  |
| 12" Retina, 2015 | MacBook8,1 | ⚠️ with limits | Keyboard and trackpad via the kernel driver applespi. Sound still uncertain. Wi-Fi via the kernel driver brcmfmac. FaceTime HD camera via [camera setup](KAMERA.md#english). |  |
| 12" Retina, 2016 / 2017 | MacBook9,1 · 10,1 | ⚠️ with limits | Keyboard and trackpad via the kernel driver applespi. Sound still uncertain. Wi-Fi via the kernel driver brcmfmac. FaceTime HD camera via [camera setup](KAMERA.md#english). |  |

<a id="imac"></a>

## iMac

| Model | Identifier | Status | Notes | Tested by |
|---|---|---|---|---|
| 17" / 20", 2006 | iMac4,1 · 4,2 | ❌ doesn't work | Core Duo processor (32-bit): Linux Mint no longer runs on it. |  |
| 17" / 20" / 24", Late 2006 | iMac5,1 · 5,2 · 6,1 | 🧪 experimental | Starts via boskoop's own 32-bit boot loader. Light mode (switches on by itself). |  |
| 20" / 24" aluminum, Mid 2007 | iMac7,1 | 🧪 experimental | ATI Radeon HD 2400 / 2600. Light mode (switches on by itself). |  |
| 20" / 24", Early 2008 | iMac8,1 | 🧪 experimental | ATI Radeon HD 2400 / 2600 or NVIDIA 8800 GS. Light mode (switches on by itself). |  |
| 20" / 24", Early 2009 | iMac9,1 | 🟢 should work | NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. With a hard disk: light mode, an SSD makes it much faster. |  |
| 21.5" / 27", Late 2009 | iMac10,1 · 11,1 | 🟢 should work | NVIDIA 9400M or ATI Radeon HD 4000. With a hard disk: light mode, an SSD makes it much faster. |  |
| 21.5" / 27", Mid 2010 | iMac11,2 · 11,3 | 🟢 should work | ATI Radeon HD 5000. With a hard disk: light mode, an SSD makes it much faster. |  |
| 21.5" / 27", Mid 2011 | iMac12,1 · 12,2 | 🟢 should work | The Radeon graphics of this series often fail (hardware fault, also under macOS). With a hard disk: light mode, an SSD makes it much faster. |  |
| 21.5" / 27", Late 2012 / Early 2013 | iMac13,1 · 13,2 · 13,3 | 🟢 should work | NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. A Fusion Drive shows up as two drives (SSD and hard disk) when installing. |  |
| 21.5" / 27", Late 2013 / Mid 2014 | iMac14,1 · 14,2 · 14,3 · 14,4 | 🟢 should work | Intel or NVIDIA graphics. A Fusion Drive shows up as two drives (SSD and hard disk) when installing. |  |
| 27" Retina 5K, Late 2014 / Mid 2015 | iMac15,1 | 🟢 should work | AMD Radeon graphics. Full 5K resolution still untested. A Fusion Drive shows up as two drives (SSD and hard disk) when installing. |  |
| 21.5" (also Retina 4K), Late 2015 | iMac16,1 · 16,2 | 🟢 should work | Wi-Fi via the kernel driver brcmfmac. A Fusion Drive shows up as two drives (SSD and hard disk) when installing. |  |
| 27" Retina 5K, Late 2015 | iMac17,1 | 🟢 should work | Full 5K resolution still untested. Wi-Fi via the kernel driver brcmfmac. A Fusion Drive shows up as two drives (SSD and hard disk) when installing. |  |
| 21.5" / 27", 2017 | iMac18,1 · 18,2 · 18,3 | 🟢 should work | Full 5K resolution still untested. Wi-Fi via the kernel driver brcmfmac. A Fusion Drive shows up as two drives (SSD and hard disk) when installing. |  |
| iMac Pro, iMac 2020 and later | iMacPro1,1 · iMac20,1 … | ❌ doesn't work | T2 chip: Linux Mint doesn't start easily, keyboard, trackpad and sound are missing. |  |

<a id="mac-mini"></a>

## Mac mini

| Model | Identifier | Status | Notes | Tested by |
|---|---|---|---|---|
| 2006 | Macmini1,1 | ❌ doesn't work | Core Duo processor (32-bit): Linux Mint no longer runs on it. |  |
| Mid 2007 | Macmini2,1 | 🧪 experimental | Intel GMA 950. Starts via boskoop's own 32-bit boot loader. Light mode (switches on by itself). |  |
| Early / Late 2009 | Macmini3,1 | 🟢 should work | NVIDIA 9400M. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. With a hard disk: light mode, an SSD makes it much faster. |  |
| Mid 2010 | Macmini4,1 | 🟢 should work | NVIDIA 320M. NVIDIA graphics: if the screen stays black at start, choose “compatibility mode” in the boot menu. With a hard disk: light mode, an SSD makes it much faster. |  |
| Mid 2011 | Macmini5,1 · 5,2 · 5,3 | 🟢 should work | Intel HD 3000 or AMD Radeon HD 6630M. With a hard disk: light mode, an SSD makes it much faster. |  |
| Late 2012 | Macmini6,1 · 6,2 | 🟢 should work | Intel HD 4000. A Fusion Drive shows up as two drives (SSD and hard disk) when installing. |  |
| Late 2014 | Macmini7,1 | 🟢 should work | Intel graphics. A Fusion Drive shows up as two drives (SSD and hard disk) when installing. |  |
| 2018 and later | Macmini8,1 | ❌ doesn't work | T2 chip: Linux Mint doesn't start easily, keyboard, trackpad and sound are missing. |  |

<a id="mac-pro"></a>

## Mac Pro

| Model | Identifier | Status | Notes | Tested by |
|---|---|---|---|---|
| 2006 / 2007 | MacPro1,1 · 2,1 | 🧪 experimental | Starts via boskoop's own 32-bit boot loader. Graphics depend on the installed card. |  |
| Early 2008 | MacPro3,1 | 🧪 experimental | Graphics depend on the installed card. |  |
| 2009 / 2010 / 2012 | MacPro4,1 · 5,1 | 🟢 should work | Plenty of power for boskoop. Graphics depend on the installed card. |  |
| Late 2013 (cylinder) | MacPro6,1 | 🟢 should work | Two AMD FirePro graphics cards, open driver. |  |
| 2019 | MacPro7,1 | ❌ doesn't work | T2 chip: Linux Mint doesn't start easily, keyboard, trackpad and sound are missing. |  |

## Good to know

- **Light mode:** at first start, boskoop checks model, memory and disk. Macs from before 2012, with less than 4 GB or with a hard disk instead of an SSD get the light mode (no window effects, snappier). You can switch it in the welcome tour.
- **Two graphics chips** (some 15" and 17" MacBook Pros): when a Mac starts Linux, its firmware switches the Intel chip off. The powerful graphics then always run. That works, but costs battery and makes the Mac warmer. We're working on it.
- **Wi-Fi:** boskoop ships the Broadcom driver for most Macs up to 2015. Newer chips (BCM43602, from 2015) use the driver in the kernel.
- **Camera:** up to about 2012 the camera works by itself. The FaceTime HD camera of the 2013 to 2017 MacBooks needs a one-time setup, see [the built-in camera](KAMERA.md#english).
- **Macs from 2016** (MacBook Pro with and without Touch Bar, 12" MacBook): keyboard and trackpad sit on a new connection, the sound on a chip without a finished driver. boskoop starts, but it's no replacement for macOS.
- **T2 chip and Apple silicon** (2018 and later, M1 and newer): boskoop doesn't run here. Many of these Macs still get macOS updates anyway.
- **Your model isn't here?** Tell us anyway through the [form](https://github.com/miccitant/boskoop/issues/new?template=4-modell.yml).

**Thanks to all testers!** Everyone who tests a model is credited under “Tested by”. You can also add it yourself: edit [MODELLE.md](MODELLE.md) or this file and send a pull request.
