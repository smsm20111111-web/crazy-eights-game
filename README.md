# Crazy Eights (الثمانية المجنونة) — Desktop, Mobile & Android APK

A complete Crazy Eights card game with special power cards, Solo AI, Pass & Play (2–4 humans on 1 phone), Wi-Fi Multiplayer Rooms (2–4 humans on separate phones), a native Windows Desktop app, and automated Android `.apk` cloud builds via GitHub Actions.

## Special Card Powers
- **8 (`★` Wild):** Play on any card and choose the new active suit.
- **7 (`⏭` Skip — This Round Only):** Skips the next player's turn once.
- **10 (`⇄` Reverse — All Game):** Reverses turn direction permanently for the rest of the match until another `10` flips it back.
- **1 / Ace (`+1 ⏭` — This Round Only):** Forces the next player to draw 1 card and skips their turn once.

## Get `CrazyEights.apk` (Cloud Build — Zero PC Installs)
1. Push this repository to GitHub (public or private).
2. Wait ~20 seconds for the **Build CrazyEights Android APK** Action to finish (green checkmark).
3. Open **Releases → Crazy Eights Android APK** (or **Actions → Build CrazyEights Android APK → Artifacts**) and download **`CrazyEights.apk`**.
4. Send **`CrazyEights.apk`** to any Android phone (WhatsApp, Telegram, Drive, etc.) and tap it to install!

## Game Modes Inside the Android App
- **Solo vs AI (Offline):** 4-Player or 1v1 against smart AI.
- **Pass & Play (`👥 Room → 1 Phone`, Offline):** 2, 3, or 4 human players sharing 1 phone with a privacy handoff screen between turns.
- **Wi-Fi Multiplayer Rooms (`👥 Room → Wi-Fi Create / Join`):** 2, 3, or 4 human players on separate phones over the same Wi-Fi. Start `Play_On_Mobile.bat` on your PC first.

## Running on Windows PC
- **Windows Desktop App:** Double-click `Play_Crazy_Eights.bat`
- **Wi-Fi Room Server (for mobile phones):** Double-click `Play_On_Mobile.bat`
