# LxH Notch — Windows 11

LxH Notch is an original C# / WPF desktop productivity hub. It uses a compact top-centred pill with hover-to-expand interaction, an OLED-dark interface, rounded cards, and customizable theme-aware Living Eyes (two slim vertical glowing eyes inside the notch).

## Build

Requirements: Windows 11 and the .NET 8 SDK with WPF support.

\`\`\`powershell
dotnet restore .\LxH-Notch\src\LxH.Notch\LxH.Notch.csproj
dotnet build .\LxH-Notch\src\LxH.Notch\LxH.Notch.csproj -c Release
dotnet run --project .\LxH-Notch\src\LxH.Notch\LxH.Notch.csproj
\`\`\`

## Included in this repository snapshot

- Borderless, topmost compact notch with hover expansion, click-to-toggle and live clock.
- Living Eyes: theme-matched colour, adjustable size/spacing/shape/glow/blink interval, on/off switch, and blink animation.
- Home, Files, Clipboard, Focus, Notes and Settings views.
- Local Notes and File Shelf (Explorer drop-in and drag-out).
- Focus countdown timer.
- Opt-in local text clipboard capture; no clipboard content is uploaded.

## Planned integrations

Media session controls and album art, Calendar sync/reminders, Weather, detailed app-by-app screen-time, complete CPU/RAM/Battery/Network monitoring, system tray, startup integration, QR phone transfer, file converters, installer, accessibility and multi-monitor polish are still in development. They are not represented as implemented and no fake live data is shown.

## Privacy and design

Settings and notes are stored under the current Windows user's Local Application Data. Clipboard capture is off by default. This is an original LxH implementation: it does not contain proprietary Vayli source code, branding or artwork.