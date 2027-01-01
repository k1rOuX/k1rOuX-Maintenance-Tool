<div align="center">

[![k1rOuX Maintenance Tool](captures/roue.svg)](../../releases/latest)

# k1rOuX Maintenance Tool

**A free app to clean, repair and diagnose Windows, no expertise needed.**

A maintenance application for Windows, written in Python with PyQt5. Author: k1rOuX.

[![Version](captures/badges/version.svg)](https://github.com/k1rOuX/k1rOuX-Maintenance-Tool/releases/latest)
[![License: GPL-3.0](captures/badges/license.svg)](LICENSE)
[![Build and tests](https://github.com/k1rOuX/k1rOuX-Maintenance-Tool/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/k1rOuX/k1rOuX-Maintenance-Tool/actions/workflows/build.yml)
[![Platform: Windows 10 | 11](captures/badges/platform.svg)](https://github.com/k1rOuX/k1rOuX-Maintenance-Tool/releases/latest)

[![Download for Windows](captures/badges/download.svg)](../../releases/latest)

🇫🇷 [Lire en français](README_FR.md)

![Demo: updates, cleanup, file deletion, startup programs, memory test, monthly maintenance, themes and languages](captures/demo_en.gif)

</div>

## At a glance

* **Everything in one place**: cleanup, software updates, startup programs, DNS, disk health, Windows errors and repair.
* **A single `.exe` file, free and open source**: no installation, no account, no ads, no telemetry.
* **You choose what gets deleted**: nothing is ticked in advance in the cleanup windows, and you are asked to confirm. The only exception: temporary files older than 24 h, which maintenance (and monthly maintenance, if you turn it on) deletes without asking again.
* **You can go back** for DNS, startup programs and orphaned entries: the original state is saved before any change.
* **Clear results**: detected problems are ranked by severity, with advice.
* **12 languages and 8 themes**, plus a theme in your own colours.

## Screenshots

|Software updates|Change DNS|
|:---:|:---:|
|![Choosing which apps to update, with download sizes](captures/mises_a_jour_en.png)|![Changing DNS servers, each one tested live](captures/changer_dns_en.png)|
|**Cleanup**|**File deletion**|
|![Choosing what to empty, with the space to free](captures/nettoyage_en.png)|![Large files to delete, with a warning for those that are also online](captures/suppression_en.png)|
|**Startup programs**|**Details of a program**|
|![Choosing which programs start with Windows](captures/demarrage_en.png)|![Details of a startup program: publisher, digital signature and fingerprint](captures/details_en.png)|
|**Monthly maintenance**|**Memory test**|
|![Choosing the day and time of the monthly maintenance](captures/mensuelle_en.png)|![Memory test report, with the result of each check](captures/memoire_en.png)|

|Performance history|
|:---:|
|![Processor, memory and disk charts, with a drop flagged](captures/performances_en.png)|

## Download

Get the latest `.exe` from the [Releases page](../../releases/latest). Its SHA-256 checksum is in `SHA256.txt`.

**SmartScreen warning:** the `.exe` is not signed yet, so Windows may show "Windows protected your PC". Click **More info**, then **Run anyway**. Only download it from this repository.

**Where to put it:** preferably in its own folder under `C:\Program Files`. Other programs cannot modify it there without administrator rights.

## Requirements

* Windows 10 or 11 (the title bar colour requires Windows 11)
* Administrator rights (requested at startup)
* `winget` for software updates

If a standard account enters the password of another administrator account at launch, the app acts on that account (temporary files, recycle bin, startup programs, settings).

## Features

### Maintenance

The **Start maintenance** button runs the ticked steps, in the order below. They are all ticked at first. The line below this button shows how many steps are ticked; click **Choose steps** to tick or untick them. The same list is in ⚙️ → *Maintenance steps*.

During maintenance, the bottom of the window shows the current step, for example “Step 2 of 7”. At the end, a sentence stays there and a summary is added to the log: no problem, or the steps to check, with the total duration.

|Step|Purpose|
|---|---|
|Restore point|Creates a restore point, which lets you take Windows back to that state but does not back up your documents, and tells you if Windows did not create a new one. If System Protection is off, offers to turn it on. If the point cannot be created, maintenance asks before continuing. If the step is unticked, a reminder appears at the start of the log and before DISM or SFC|
|Disk health|Shows the status of the physical disks; skipped if they were read successfully less than an hour ago|
|Recent Windows errors|Summarises important errors from the last 7 days, without changing anything; skipped in the same way|
|Driver status|Lists devices reported as faulty or disabled, without changing anything; skipped in the same way|
|Temp cleanup|Deletes temporary files created and last modified more than 24 hours ago|
|Empty recycle bin|Permanent deletion, on all drives, after a confirmation showing the number of items and the size|
|Flush DNS cache|Clears the remembered addresses (`ipconfig /flushdns`), useful if a site no longer opens. Does not touch your history or passwords|
|Check the disk (CHKDSK)|Scans `C:` without restarting (`chkdsk C: /scan`)|
|Check the Windows image (DISM)|Checks the Windows image and repairs it only if needed|
|Check system files (SFC)|Checks system files|

Windows components and orphaned entries are not part of it: they are run separately, from the *Cleanup* and *Software* groups.

Each step can also be run on its own. **Stop after current step** does not interrupt the operation in progress.

**DISM and SFC** are mainly useful for corrupted files or strange bugs. They can take a long time. Do not interrupt them: the application blocks closing and automatic sleep while they run (sleep is also blocked during software updates, the performance measurement and the memory test). It cannot prevent a forced shutdown or a power cut.

SFC results are read from Windows' log (`CBS.log`), so they are understood whatever the language of Windows: healthy, repaired, not repaired, waiting for a restart, check impossible, or unrecognised.

DISM scans the image first and only runs the repair (`RestoreHealth`) if corruption is detected or the scan result is not recognised. Common errors are explained along with their code; the useful DISM and SFC output (last 2,000 characters per command) is included in the saved log.

When an operation fails, the log explains it in a few lines, with a tip. The technical output from Windows only appears in the saved log.

If CHKDSK reports a problem, a button offers to check and repair the disk at the next restart (`chkdsk /f /r`). The PC cannot be used during this time, sometimes for several hours. Back up your data first. Bad sectors already known to Windows are reported whatever its language; if the CHKDSK summary is not recognised, “—” is shown.

### Disk cleanup

* **Disk space**: largest folders and files on `C:`. Uses parallel reads on an SSD. A button then lets you choose files to delete. Files that exist only online (OneDrive or a similar service) take no space on the disk: they are neither counted nor offered, and the log shows how many there are.
* **Windows components**: removes old component versions (WinSxS). The `/ResetBase` option, unchecked by default and confirmed separately, frees more space but makes installed updates impossible to uninstall.

### Software

* **Check for updates**: lists `winget` updates, then lets you choose which ones to install, showing each download size when the publisher's server provides it. While installing, one segment per app shows progress, with the downloaded amount and speed when Windows provides them.
* **Startup programs**: lists and disables items launched with Windows.
* **Orphaned entries**: uninstalled software still listed, startup entries and App Paths pointing to a missing file, empty startup values. Nothing is ticked by default; a backup is written to `%LOCALAPPDATA%\k1rOuX\sauvegardes_registre` (`.reg` file) before anything is deleted. Backups can be restored from the window, from the most recent to the oldest; an entry recreated in the meantime is never overwritten.

### Network

* **Network test**: checks the gateway, internet and DNS, with a summary showing where the fault is (cable or Wi-Fi, router, provider, DNS) and flagging an unstable connection. Each configured DNS server (IPv4 and IPv6) is queried; if none answers while others do, the app offers to change them: a list adapted to your country, grouped by protection type and tested live, with your original settings saved and restorable. If it fails, a button offers a gentle repair (DNS cache and IP address). Only if that is not enough, a Winsock and TCP/IP reset is offered, after confirmation and saving the configuration; a restart is required.
* **Change DNS**: available even when everything works. Your current servers are tested, then you pick from the same list as the network test. For each service, the app shows everything it says it blocks (malicious sites, fake sites, ads…), or that it blocks nothing. Original settings are saved and restorable.

### Deleting files

* Nothing is ticked by default, and confirmation is required.
* The recycle bin is selected by default. If you untick it, deletion is **permanent**.
* If a file is too big for the recycle bin, Windows asks whether to delete it permanently. The log then says what really happened to each file: recycle bin, permanent deletion or file kept.
* Deleting a file synced with OneDrive or a similar service also deletes it online and on your other devices. A cloud marks these files in the list, and the confirmation asks you to tick a box before deleting them. The log then reminds you where to find them if it was a mistake.
* Recognised: OneDrive, services that declare their folder to Windows, Dropbox and Google Drive. Another service that uses an ordinary folder may not be.
* System folders are not offered, including `Windows.old`, which lets you go back to the previous version of Windows (Windows deletes it by itself 10 days after the upgrade). A large file may still be a document or application data: only tick what you recognise.

### Startup programs

* Untick an item, then click **Apply**. Nothing is uninstalled: the item just no longer starts with Windows. Restart to check the change.
* **Undo my changes** restores the original state.
* **Hide Microsoft items**, ticked when the window opens, only hides programs recognised as Microsoft's by their location in Windows or by their digital signature. When in doubt, the item stays visible.
* **Details** (or double-click): what the item is, when it starts, its software, its publisher and its digital signature, with a sentence saying what that signature proves. Below, the technical details: permissions, last run of a task, where the item is declared, command, file, version, size, date and SHA-256 fingerprint (computed on your PC).
* In this window, **Open folder** shows the file without running it; **Search the web** sends only the item name and file name; **View on VirusTotal** opens what antivirus engines say about this file, without ever sending it: only its fingerprint is transmitted. A file VirusTotal does not know proves nothing, and a single alert may be a mistake.
* The ⚠️ sign indicates likely security software or a driver. An item without this sign may also be important.
* Detection does not cover everything (drivers, Explorer extensions). Microsoft Sysinternals Autoruns is more complete.

## Diagnostics and cleanup

* **Disk health**: read directly from the drive using the NVMe health log, or for SATA the standard ATA device statistics then SMART attributes. Shows temperature, SSD wear, power-on hours, data written, power cycles, unsafe shutdowns and bad sectors (media errors on NVMe). A value the drive does not provide is omitted or shown as "—"; USB enclosures and RAID modes often hide them.
* **Recent Windows errors**: blue screens, unexpected shutdowns, disk and hardware errors, graphics driver resets over 7 days. Common stop codes are named with a likely lead, which points a direction without proving the cause; if you overclock, go back to stock settings first. Disk errors are detailed disk by disk with matching advice; those from a disk that is no longer present (removed USB drive) are shown as information, unless they are bad blocks or file system damage.
* **Battery health** (laptops only): current capacity compared with the original one, plus charge cycles, read from `powercfg /batteryreport`. Below 80% the battery is reported as worn; below 60%, replacing it is worth considering. Changes nothing on the PC.
* **Driver status**: devices reported as faulty or disabled.
* **Performance measurement**: rates the processor, memory and system disk (out of 9.9, with measured speeds) using WinSAT, the tool built into Windows. Takes 1 to 3 minutes; a laptop must be plugged in. No graphics score is shown, as Windows no longer measures it.
  * **History**: every measurement is kept, and those Windows has stored are imported. Four charts show how the processor, memory and disk evolve; click one to enlarge it, with the free space, disk temperature and disk wear at the time of the measurement. On this enlarged chart, a checkbox shows every measurement instead of each day's median, and **−** and **+** set the period shown; these controls only appear when there are enough measurements. The full list can be saved as a CSV file.
  * **Comparison**: the reference comes from your first three days of measurements, and starts over if the hardware changes. A drop of more than 20% suggests measuring again; it is flagged 🟠 only if the next measurement confirms it.
  * **While measuring**: the current step and the system disk temperature are shown. The measurement stops on request, or if this disk reaches the critical limit it reports itself.
* **Memory test**: for 5, 15 or 30 minutes, or any duration you choose (up to 12 hours), repeatedly runs five tests on free memory, using several cores: all 0s then all 1s, one different bit at a time, random data, block copy and data retention. Memory is scanned in both directions, to also catch a cell damaged by writing to its neighbour, and Windows is asked to keep it off the disk during the test. If other programs run short of memory, the test gives some back to them, then takes it back once it is free again. The current test and the errors found are shown below the log; the summary gives the result of each test and the memory left untested. An error points to a real problem; no error guarantees nothing for the memory left to Windows and your programs. After an error, two buttons help confirm it: the website of Memtest86+, an open source tool that starts from a USB drive, and Windows Memory Diagnostic.
* **Pending restart**: flagged at startup and before DISM or SFC.
* **Cleanup**: first measures reclaimable space, then empties only what you tick (temporary files, Windows Update downloads, Edge, Chrome and Firefox caches). Nothing is ticked by default. Browsers must be closed: the window names any that are still open. Maintenance only empties temporary files. Only the two usual Windows temporary folders are emptied (`%LOCALAPPDATA%\Temp` and `C:\Windows\Temp`). If the `TEMP` variable points somewhere else, or if one of these folders is replaced by a junction, it is not cleaned and the app says so.
* **System information**: Windows version, hardware, memory, network and security.

## Report, scheduled maintenance and help

* **HTML report**: reads system information, disks and network in parallel, then saves a report with the results of the session, and opens it.
* **Cancel scan**: interrupts the disk space analysis.
* **Closing during a scan**: the window can be closed during a simple check (disks, errors, network…), even if Windows no longer answers. During an operation that changes the PC, it stays open until the end.
* **Scheduled monthly maintenance** (⚙️): every month, it deletes temporary files older than 24 h, checks the disk (CHKDSK), the Windows image and the system files (DISM and SFC), and reads disk health, recent errors and driver status. It checks without repairing. A notification tells you when it starts and when it ends. While it runs, and only then, the app's logo spins near the clock (Windows may place it behind the ^ arrow); hover over it to see the current step. If a problem is found, the app recommends the right repair the next time you open it. By default, it runs on the 1st of each month at 12:00, even on battery; you can choose the day (1 to 28) and the time, and the next date is shown in ⚙️. If the PC is off, if you are signed out or if the app is open at that time, it runs later, about 10 minutes after you sign in. The `.exe` must be in `C:\Program Files`. After an update, open the new version once from that folder: the task will then use it. Turn the option off before moving or deleting the `.exe`.
* **About** (⚙️): version, README and error log. **Clear** deletes this log after confirmation; **Open folder** shows its file.

## Comfort

* **Dashboard**: four tiles above the log (disks, free space, Windows errors, drivers), coloured by severity. Free space is read immediately; the other three stay grey until checked. Click a tile to run its check.
* **Check at startup**: disk health, Windows errors and drivers are checked when the app opens, without changing anything. Can be turned off in ⚙️.
* **Custom theme** (⚙️ → Theme → Custom…): pick 11 colors, with a preview. Select the entry again to edit them. Stored in the `perso` subkey.
* **Windows notifications**: when a long operation ends (can be turned off in ⚙️) and when a new version is available. Clicking the notification brings the window back to the front. These notifications add no icon near the clock, unless Windows does not show them without one: the icon then stays for 15 seconds at most.
* **New versions**: with your consent (asked at first launch, adjustable in ⚙️), the app asks GitHub at startup and shows a button when a newer version exists. Nothing is downloaded or installed automatically.
* **Status bar**: date of last maintenance (highlighted after 30 days; it changes after a maintenance run that reached its end or a monthly maintenance, not after a single operation) and pending restart.
* **Taskbar**: shows the progress of the operation.
* **Log**: **Clear** button; **A−** and **A+**, at the bottom of the log, or `Ctrl` + mouse wheel change the text size, which is remembered. Long paths from the disk analysis are shortened; the full path appears on hover and is kept in copied text and in the saved log.
* **Windows scaling**: the whole window follows the Windows setting (125%, 150%, 250%…). In the cleanup, update and file deletion windows, clicking or tapping the text ticks the line.
* **Touch screen**: slide your finger to scroll the log, the side panel, lists and texts. Nothing is ticked or started while your finger slides. To select text, use the mouse or the touchpad.
* **Side panel**: five groups, *Cleanup*, *Software*, *Network*, *Diagnostics* and *Check and repair*. They are closed when the app opens; click a title to open or close one. The **Restore point** button always stays visible below *Start maintenance*.
* **Settings export / import** (⚙️): theme and custom colors, ticked steps, notifications, check at startup, log text size, software excluded from updates, as a `.json` file. The language, consent for the new version check and the history are not transferred.
* **Severity levels**: detected problems are marked 🔴 critical, 🟠 to watch or 🔵 information, with advice.
* **End alerts**: only for DISM, SFC, Windows components, updates, the memory test and operations longer than 60 s. Can be turned off in ⚙️.

## Settings (⚙️)

* **Maintenance steps**: at the top of the menu, the same list as below the **Start maintenance** button.
* **Language**: French, English, German, Russian, Chinese, Japanese, Arabic, Spanish, Portuguese, Italian, Polish, Korean. On first launch, the Windows language is used, otherwise English.
* **Theme**: Light, Dark, Brass, Phosphor, Ocean, Violet night, Sepia or CX tribute (matching the logo). On first launch: CX tribute if Windows is in dark mode, Light otherwise.
* **End alerts (long operations)**: on or off.
* **Check at startup** and **Notify me of new versions**: on or off.
* **Scheduled monthly maintenance**: turn it on, choose the day and the time, or turn it off. Its next date is shown next to it.
* **Export / import settings** and **About**.

Messages returned by Windows tools remain in the system language.

## Where settings are stored

### Windows Registry

```
HKEY_CURRENT_USER\Software\k1rOuX\MaintenanceTool
```

|Value or subkey|Content|
|---|---|
|`langue`|Language code (`fr`, `en`, `de`…)|
|`theme`|`clair` (light), `sombre` (dark), `laiton` (brass), `phosphore` (phosphor), `ocean`, `violet`, `sepia`, `cx` or `perso` (custom theme)|
|`notifications`|`oui` (yes) or `non` (no)|
|`analyse_demarrage`|`oui` (yes) or `non` (no)|
|`maj_auto`|New version check: `oui` (yes) or `non` (no)|
|`maj_vue`|Last new version announced|
|`maintenance`|Date of the last maintenance|
|`mensuelle\`|Monthly maintenance: date of the last one, interruption and recommended repair|
|`taille_journal`|Log text size|
|`replie\`|Collapsed groups of the side panel|
|`perso\`|Custom theme colors|
|`etape\`|Steps ticked for maintenance|
|`dernier\`|Date and result of the last run of each operation|
|`maj_exclues`|Software unticked in updates|
|`geometrie`|Window size and position|
|`geometrie_echelle`|Windows scaling when that size was saved|

A value only appears once it has been saved.

```
HKEY_LOCAL_MACHINE\Software\k1rOuX\MaintenanceTool
```

|Subkey|Content|
|---|---|
|`Origine\`|Original state of the startup programs and original DNS settings, for each Windows account|
|`Sauvegardes\`|Checksums that verify the backups of orphaned entries|

**Do not delete these two subkeys** if you want to be able to undo or restore. A program without administrator rights cannot change them; the PC's other accounts can read them.

### Files

Folder `%LOCALAPPDATA%\k1rOuX\`:

|File|Content|
|---|---|
|`historique_performances.json`|Performance test history|
|`demarrage_original.json`, `dns_precedent.json`|Original settings saved by a version older than v1.44. v1.44 takes them over the first time it starts, then no longer reads these files.|
|`*_copie.json`|Copies of these three files, used if one of them is damaged|
|`*_abime_*.json`|Files found damaged, set aside instead of being overwritten|
|`network_*.txt`|Network configuration saved before a reset, easy to read. Contains your IP and MAC addresses.|
|`network_*_netsh.txt`|The same configuration, in a file Windows can read back. To put it back: `netsh exec "path of the file"` in an administrator Terminal. Contains your IP addresses.|
|`coche_*.png`|Checkbox tick images for each theme, recreated by the application|
|`erreurs.log`|Application errors; beyond 500 KB, the oldest go to `erreurs.log.ancien`|
|`maintenance_auto.log`|Result of the last scheduled maintenance|
|`sauvegardes_registre\`|Backups made before deleting orphaned entries|

The log is only saved if you click **Save log**, to a location of your choice. It may contain the PC name, local IP address, MAC addresses, file paths and command output: review it before sharing.

### Reset

Close the application, then delete the `HKEY_CURRENT_USER\Software\k1rOuX\MaintenanceTool` key with `regedit`. Settings are specific to each Windows account.

Do not delete the key of the same name in `HKEY_LOCAL_MACHINE`: it is used to undo and restore (see above).

## FAQ

### Why does Windows say "Windows protected your PC"?

The `.exe` is not signed yet, and SmartScreen is wary of programs it does not know. Download it only from this repository, then click **More info** and **Run anyway**.

### Does the app delete anything without asking?

- **Cleanup**, **Deleting files** and **Orphaned entries**: only what you tick is deleted, and nothing is ticked at first.
- **Maintenance**: temporary files created and last modified more than 24 hours ago are deleted without a further question. The recycle bin is emptied only after confirmation. Each step can be unticked with **Choose steps**.
- **Monthly scheduled maintenance**, if you turn it on: the same temporary files are deleted automatically. Nothing else is deleted, and nothing is repaired without you.

### Why does a software update fail?

Common causes: the software is open, the publisher's file does not match the hash winget knows, or winget cannot update that software. Close it and try again, or update it from the software itself or its official website. A hash mismatch is a safeguard: do not bypass it. To stop being offered an update for a program, untick it: the choice is remembered.

### What does "unknown size" mean?

The publisher's server did not give the size of the download. The update still works. Closing and reopening the window searches again.

### Why does the app offer to turn on System Protection?

Without it, Windows cannot create restore points. It is only turned on if you answer **Yes**, and it reserves space on the Windows drive.

### What happens if the restore point cannot be created?

Maintenance pauses and asks what to do: continue without it, or cancel before the next steps. **Cancel** is the default choice, and the reason for the failure is in the log. If Windows simply keeps a recent point (by default, it only creates one every 24 hours), maintenance continues without asking.

## Code layout

|File|Role|
|---|---|
|`main.py`|User interface|
|`core.py`|Maintenance operations|
|`demarrage.py`|Startup programs|
|`langues.py`|French and English texts|
|`traductions.py`|Other languages|
|`extras.py`|About, HTML report|
|`mensuelle.py`|Monthly maintenance: scheduled task and background run|
|`parcours.py`|Fast disk space scan|
|`orphelins.py`|Orphaned registry entries: detection, backup, restore|
|`maj.py`|New version check on GitHub|
|`codes_arret.py`|Blue screen stop codes|
|`tests/`|Automated tests, run before each build|
|`captures/`|README images and the scripts that create them, not in the `.exe`|
|`reglages.py`|Settings export and import|
|`gravite.py`|Severity levels of detected problems|
|`tableau.py`|Dashboard logic|
|`perso.py`|Custom theme|
|`questions.py`|Yes / No confirmations in the app's language|
|`icones.py`|Side panel icons and notification area logo|
|`affichage.py`|Windows scaling, window sizes, check lists, menus and log|
|`version_exe.py`|Version information of the `.exe`|
|`notification.py`|Windows notifications, without an icon near the clock, and the animated logo of the monthly maintenance|
|`memoire.py`|Free memory test|
|`performances.py`|Performance measurement (WinSAT)|
|`historique.py`|Measurement history: storage and comparison|
|`courbes.py`|Performance history window|
|`serveurs_dns.py`| DNS testing and switching |
|`smart.py`|Direct disk health reading (NVMe, SMART)|
|`diagnostic.py`|Diagnostics and cleanup preview|
|`erreurs.py`|Error log and failure explanations|
|`originaux.py`|Original settings (startup, DNS), protected in the registry; history file, saved twice|
|`suppression.py`|Safe deletion: links are never followed|
|`systeme.py`|Windows programs and folders, located in a tamper-proof way|
|`suivi_maj.py`|Software update tracking|
|`barre_segmentee.py`|Progress bar: one cell per program|
|`tailles.py`|Download sizes|
|`version.py`|Version number|
|`icone.ico`|Icon|

## License

Copyright © 2026 k1rOuX.

This program is free software, distributed under the terms of the GNU General Public License, version 3 (see the `LICENSE` file). It comes with no warranty. It uses PyQt5, distributed under GPL v3.

## Code signing policy

**Status:** current releases are **not signed**. An application to SignPath Foundation is being considered.

If approved: free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

Team roles:

* Author and reviewer: [k1rOuX](https://github.com/k1rOuX)
* Approver of each signing request: [k1rOuX](https://github.com/k1rOuX)

## Privacy

This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it. It contains no telemetry. The network test, *Change DNS* and the software update check (`winget`) use the network only when you run them. The network test pings your router, Cloudflare and, if needed, a second public address, and sends a test DNS query (for a Microsoft site, then for `example.com` if the server does not answer) to your DNS servers and a few public ones (Cloudflare, Google, plus Yandex in Russia or AliDNS in China); only if yours do not answer does it also query the other services in the list. *Change DNS* sends the same test query to your servers and to every service it offers. After a DNS change or restore, the servers now in use are tested as in the network test. If your servers seem silent, the app also asks Windows to look up a random name under `microsoft.com`, which contains no information about you or your PC. When the update selection window opens, the app asks the publishers' servers for the size of each installer, without downloading it. In *Startup programs*, the *Search the web* button in the details opens a Google search in your browser with the item's name and its file name, never its location. In the same place, *View on VirusTotal* opens that file's page on `virustotal.com` using its fingerprint (SHA-256), a code computed on your PC and shown in this window. Nothing is sent before that click, and neither the file, nor its name, nor its location ever is. To check a digital signature, when *Startup programs* or its details open, Windows may ask the authority that issued the certificate whether it is still valid, without sending the file or its name. After an error in the *Memory test*, the *Memtest86+ website* button opens `memtest.org` in your browser, once you accept the question; the application sends and downloads nothing there. The DISM repair, when needed, may download files from Windows Update. The performance history (dates, speeds, processor and disk names) stays on your PC, in `%LOCALAPPDATA%\k1rOuX`, and can be cleared from its window. Checking for a new version of this app contacts GitHub only if you accept it at first launch, enable it in ⚙️, or click the button in *About*; only the app version is sent, along with what any web request carries (such as your IP address). Nothing is downloaded or installed automatically.

